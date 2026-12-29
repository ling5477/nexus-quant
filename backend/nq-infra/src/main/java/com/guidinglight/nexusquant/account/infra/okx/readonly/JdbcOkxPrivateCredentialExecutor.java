package com.guidinglight.nexusquant.account.infra.okx.readonly;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxPrivateCredentialContext;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadError;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadException;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxPrivateReadTransport;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxPrivateRealTransport;
import com.guidinglight.nexusquant.adapter.okx.provider.model.OkxPilotPrerequisiteRequest;
import com.guidinglight.nexusquant.adapter.okx.provider.model.OkxPilotPrerequisiteSnapshot;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxPrivateEnvironment;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateReadRequest;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateReadResult;
import com.guidinglight.nexusquant.adapter.okx.provider.OkxSpotProviderTransport;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.Arrays;
import java.util.Objects;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Function;

import org.springframework.dao.support.DataAccessUtils;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * 按 owner/account/type 唯一选择并在 JDBC infrastructure 内临时解密 OKX credential。
 *
 * <p>先 count 后 decrypt，确保 0/>1 候选不会解密；callback 同步执行且 context 在 finally 清零。
 * PostgreSQL/JDBC 解密结果必须短暂经过不可清理 String，这是已接受 P2，绝不跨出本类。</p>
 */
public final class JdbcOkxPrivateCredentialExecutor implements OkxPrivateCredentialExecutor {

    public static final String OKX_API_V5 = "OKX_API_V5";

    private final JdbcTemplate jdbcTemplate;
    private final ObjectMapper objectMapper;
    private final String masterKey;
    private final OkxPrivateReadTransport transport;

    public JdbcOkxPrivateCredentialExecutor(
            JdbcTemplate jdbcTemplate,
            ObjectMapper objectMapper,
            String masterKey,
            OkxPrivateReadTransport transport
    ) {
        this.jdbcTemplate = Objects.requireNonNull(jdbcTemplate, "jdbcTemplate must not be null");
        this.objectMapper = Objects.requireNonNull(objectMapper, "objectMapper must not be null");
        if (masterKey == null || masterKey.isBlank()) {
            throw new IllegalArgumentException("credential master key must be configured");
        }
        this.masterKey = masterKey;
        this.transport = Objects.requireNonNull(transport, "transport must not be null");
    }

    @Override
    public <T> T withActiveCredential(
            Long ownerId,
            Long exchangeAccountId,
            String credentialType,
            CredentialCallback<T> callback
    ) {
        try {
            return executeScoped(ownerId, exchangeAccountId, null, credentialType, Selection.EXISTING, null, callback);
        } catch (OkxPrivateReadException ex) {
            throw ex;
        } catch (Exception ex) {
            // JDBC/decrypt/Jackson cause 可能携带 payload 或参数片段，不保留原始 cause/message。
            throw new OkxPrivateReadException(OkxPrivateReadError.AUTHENTICATION_FAILURE);
        }
    }

    @Override
    public <T> T withActiveCredential(
            Long ownerId,
            Long exchangeAccountId,
            Long credentialId,
            String credentialType,
            CredentialCallback<T> callback
    ) {
        try {
            return executeScoped(ownerId, exchangeAccountId, credentialId, credentialType, Selection.EXISTING, null, callback);
        } catch (OkxPrivateReadException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new OkxPrivateReadException(OkxPrivateReadError.AUTHENTICATION_FAILURE);
        }
    }

    /** Demo 只读调用方只能读取配置与余额，不能传入环境或访问交易 session。 */
    public <T> T withVerifiedDemoCredential(
            long ownerId, long accountId, long credentialId, Duration maximumProbeAge,
            Function<DemoReadSession, T> callback) {
        if (maximumProbeAge == null || maximumProbeAge.isZero() || maximumProbeAge.isNegative()) {
            throw new OkxPrivateReadException(OkxPrivateReadError.PERMISSION_BLOCKED);
        }
        var maximumAgeSeconds = BigDecimal.valueOf(maximumProbeAge.getSeconds())
                .add(BigDecimal.valueOf(maximumProbeAge.getNano(), 9));
        return executeDemo(ownerId, accountId, credentialId, Selection.DEMO_BALANCE, maximumAgeSeconds, callback);
    }

    /** 已通过结构验证的 Demo 凭证只允许人工探测读取 account/config。 */
    public OkxPrivateReadResult readDemoPermissionConfiguration(
            long ownerId, long accountId, long credentialId, String expectedIp, Runnable assertOutboundAllowed) {
        return executeDemo(ownerId, accountId, credentialId, Selection.DEMO_PROBE, null, session -> {
            assertOutboundAllowed.run();
            return session.configuration(expectedIp);
        });
    }

    private <T> T executeDemo(long ownerId, long accountId, long credentialId, Selection selection,
            BigDecimal maximumAgeSeconds, Function<DemoReadSession, T> callback) {
        try {
            return executeScoped(ownerId, accountId, credentialId, OKX_API_V5, selection, maximumAgeSeconds, session ->
                    callback.apply(new DemoReadSession() {
                        @Override
                        public OkxPrivateReadResult configuration(String expectedIp) {
                            return session.execute(OkxPrivateReadRequest.accountConfiguration(expectedIp),
                                    OkxPrivateEnvironment.DEMO);
                        }

                        @Override
                        public OkxPrivateReadResult balances() {
                            return session.execute(OkxPrivateReadRequest.allAccountBalances(), OkxPrivateEnvironment.DEMO);
                        }
                    }));
        } catch (OkxPrivateReadException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new OkxPrivateReadException(OkxPrivateReadError.AUTHENTICATION_FAILURE);
        }
    }

    public interface DemoReadSession {
        OkxPrivateReadResult configuration(String expectedIp);

        OkxPrivateReadResult balances();
    }

    private <T> T executeScoped(
            Long ownerId,
            Long exchangeAccountId,
            Long credentialId,
            String credentialType,
            Selection selection,
            BigDecimal maximumAgeSeconds,
            CredentialCallback<T> callback
    ) throws Exception {
        requirePositive(ownerId, "ownerId");
        requirePositive(exchangeAccountId, "exchangeAccountId");
        if (credentialId != null) {
            requirePositive(credentialId, "credentialId");
        }
        if (!OKX_API_V5.equals(credentialType)) {
            throw new OkxPrivateReadException(OkxPrivateReadError.CREDENTIAL_UNAVAILABLE);
        }
        Objects.requireNonNull(callback, "callback must not be null");

        String countSql = credentialSelectionSql("COUNT(1)", credentialId != null, selection);
        Object[] countArguments = selectionArguments(exchangeAccountId, credentialType, ownerId, credentialId);
        Integer count = jdbcTemplate.queryForObject(countSql, Integer.class, countArguments);
        int candidates = count == null ? 0 : count;
        if (candidates == 0) {
            throw new OkxPrivateReadException(OkxPrivateReadError.CREDENTIAL_UNAVAILABLE);
        }
        if (candidates != 1) {
            throw new OkxPrivateReadException(OkxPrivateReadError.CREDENTIAL_CONFLICT);
        }

        String decryptSql = credentialSelectionSql("pgp_sym_decrypt(c.encrypted_payload, ?)", credentialId != null, selection);
        Object[] decryptArguments = decryptArguments(exchangeAccountId, credentialType, ownerId, credentialId);
        String decryptedPayload;
        if (selection == Selection.DEMO_BALANCE) {
            // 用解密语句自己的数据库时钟计算年龄，拒绝空值、未来时间和超龄证明。
            String freshProof = " AND EXTRACT(EPOCH FROM (clock_timestamp() - c.last_permission_probe_at)) BETWEEN 0 AND ?";
            Object[] demoArguments = Arrays.copyOf(decryptArguments, decryptArguments.length + 1);
            demoArguments[demoArguments.length - 1] = maximumAgeSeconds;
            var rows = jdbcTemplate.queryForList(decryptSql + freshProof, String.class, demoArguments);
            // 仍匹配同一个凭证时按权限拒绝，保留凭证生命周期竞争已有的错误分类。
            if (rows.isEmpty() && Integer.valueOf(1).equals(jdbcTemplate.queryForObject(countSql, Integer.class, countArguments))) {
                throw new OkxPrivateReadException(OkxPrivateReadError.PERMISSION_BLOCKED);
            }
            decryptedPayload = DataAccessUtils.requiredSingleResult(rows);
        } else {
            decryptedPayload = jdbcTemplate.queryForObject(decryptSql, String.class, decryptArguments);
        }
        char[] apiKey = null;
        char[] secretKey = null;
        char[] passphrase = null;
        try {
            JsonNode payload = objectMapper.readTree(decryptedPayload);
            apiKey = required(payload, "apiKey").toCharArray();
            secretKey = required(payload, "secretKey").toCharArray();
            passphrase = required(payload, "passphrase").toCharArray();
            try (OkxPrivateCredentialContext credential = new OkxPrivateCredentialContext(
                    apiKey,
                    secretKey,
                    passphrase
            )) {
                Thread ownerThread = Thread.currentThread();
                AtomicBoolean active = new AtomicBoolean(true);
                CredentialSession session = new CredentialSession() {
                    @Override
                    public OkxPrivateReadResult execute(
                            OkxPrivateReadRequest request,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return transport.execute(request, credential, environment);
                    }

                    @Override
                    public OkxPilotPrerequisiteSnapshot observePrerequisites(
                            OkxPilotPrerequisiteRequest request,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().observePrerequisites(request, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.PlaceResponse placeLimit(
                            OkxSpotProviderTransport.PlaceCommand command,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().placeLimit(command, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.OrderResponse queryOrder(
                            OkxSpotProviderTransport.OrderCommand command,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().queryOrder(command, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.CancelResponse cancelOrder(
                            OkxSpotProviderTransport.CancelCommand command,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().cancelOrder(command, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.OrderResponse readOrder(
                            OkxSpotProviderTransport.OrderCommand command,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().readOrder(command, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.FillResponse readFills(
                            OkxSpotProviderTransport.FillCommand command,
                            OkxPrivateEnvironment environment
                    ) {
                        requireActive();
                        return realTransport().readFills(command, credential, environment);
                    }

                    @Override
                    public OkxSpotProviderTransport.ClockResponse readClock(
                            OkxSpotProviderTransport.ClockCommand command
                    ) {
                        requireActive();
                        return realTransport().readClock(command);
                    }

                    private OkxPrivateRealTransport realTransport() {
                        if (!(transport instanceof OkxPrivateRealTransport value)) {
                            throw new OkxPrivateReadException(OkxPrivateReadError.CREDENTIAL_UNAVAILABLE);
                        }
                        return value;
                    }

                    private void requireActive() {
                        if (!active.get() || Thread.currentThread() != ownerThread) {
                            throw new OkxPrivateReadException(OkxPrivateReadError.AUTHENTICATION_FAILURE);
                        }
                    }
                };
                try {
                    return Objects.requireNonNull(
                            callback.execute(session),
                            "credential callback result must not be null"
                    );
                } finally {
                    // session 即使被外部捕获也会立即失效，且跨线程调用始终拒绝。
                    active.set(false);
                }
            }
        } finally {
            clear(apiKey);
            clear(secretKey);
            clear(passphrase);
        }
    }

    private enum Selection { EXISTING, DEMO_PROBE, DEMO_BALANCE }

    private static String credentialSelectionSql(String projection, boolean exactCredential, Selection selection) {
        return """
                SELECT %s
                FROM exchange_account_credentials c
                JOIN exchange_accounts a
                  ON a.exchange_account_id = c.exchange_account_id
                WHERE c.exchange_account_id = ?
                  AND c.credential_type = ?
                  AND c.is_active = TRUE
                  AND c.credential_status = 'ACTIVE'
                  AND c.revoked_at IS NULL
                  AND c.rotated_at IS NULL
                  AND a.owner_user_id = ?
                  AND a.exchange_code = 'OKX'
                  AND a.status = 'ACTIVE'
                %s
                %s
                %s
                """.formatted(
                projection,
                exactCredential ? "  AND c.credential_id = ?" : "",
                selection != Selection.EXISTING ? """
                          AND a.trade_env = 'SIM'
                          AND a.tenant_id = nq_current_tenant_id()
                          AND c.verification_status = 'VERIFIED'
                        """ : "",
                // 余额读已通过策略。解密时再确认可变权限事实，拒绝检查后已降级的凭证。
                selection == Selection.DEMO_BALANCE ? """
                          AND c.permission_probe_status = 'SUCCEEDED'
                          AND c.permission_scope = 'READ_ONLY'
                          AND c.ip_allowlist_probe_status = 'PASSED'
                          AND c.withdraw_enabled = FALSE
                        """ : ""
        );
    }

    private static Object[] selectionArguments(
            Long exchangeAccountId,
            String credentialType,
            Long ownerId,
            Long credentialId
    ) {
        return credentialId == null
                ? new Object[]{exchangeAccountId, credentialType, ownerId}
                : new Object[]{exchangeAccountId, credentialType, ownerId, credentialId};
    }

    private Object[] decryptArguments(
            Long exchangeAccountId,
            String credentialType,
            Long ownerId,
            Long credentialId
    ) {
        return credentialId == null
                ? new Object[]{masterKey, exchangeAccountId, credentialType, ownerId}
                : new Object[]{masterKey, exchangeAccountId, credentialType, ownerId, credentialId};
    }

    @Override
    public String toString() {
        return "JdbcOkxPrivateCredentialExecutor[REDACTED]";
    }

    private static String required(JsonNode payload, String field) {
        JsonNode value = payload == null ? null : payload.get(field);
        if (value == null || value.isNull() || value.asText().isBlank()) {
            throw new IllegalArgumentException("credential payload is incomplete");
        }
        return value.asText();
    }

    private static void clear(char[] value) {
        if (value != null) {
            Arrays.fill(value, '\0');
        }
    }

    private static void requirePositive(Long value, String field) {
        if (value == null || value <= 0) {
            throw new IllegalArgumentException(field + " must be positive");
        }
    }
}
