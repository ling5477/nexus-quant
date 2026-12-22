package com.guidinglight.nexusquant.account.infra.okx.readonly;

import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountCredentialRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountRepository;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxIpAddressNormalizer;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxIpAllowlistStatus;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadException;
import com.guidinglight.nexusquant.livecontrol.deployment.model.ScopedCredentialCapability;
import com.guidinglight.nexusquant.livecontrol.deployment.model.ScopedCredentialReference;
import com.guidinglight.nexusquant.livecontrol.deployment.policy.ScopedCredentialCapabilityPolicy;
import com.guidinglight.nexusquant.risk.domain.model.KillSwitchSnapshot;
import com.guidinglight.nexusquant.risk.domain.model.KillSwitchStatus;
import com.guidinglight.nexusquant.risk.service.KillSwitchService;
import java.time.Clock;
import java.time.Duration;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.Semaphore;
import java.util.function.BooleanSupplier;

import static com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceObservation.Status.*;
import static com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceObservation.unavailable;

/** 人工读取 SIM 账户绑定的 OKX Demo 外部余额。所有结果仅存在于当前响应中。 */
public final class OkxDemoBalanceService {
    private static final long READ_COOLDOWN_NANOS = Duration.ofSeconds(1).toNanos();
    private static final Set<String> READ_ONLY = Set.of("READ_ONLY");

    private final ExchangeAccountRepository accounts;
    private final ExchangeAccountCredentialRepository credentials;
    private final JdbcOkxPrivateCredentialExecutor executor;
    private final ScopedCredentialCapabilityPolicy credentialPolicy;
    private final KillSwitchService killSwitch;
    private final BooleanSupplier outboundAllowed;
    private final Clock clock;
    private final String expectedIp;
    private final Semaphore readPermit = new Semaphore(1);
    private long nextRead = System.nanoTime();

    public OkxDemoBalanceService(ExchangeAccountRepository accounts, ExchangeAccountCredentialRepository credentials,
                                 JdbcOkxPrivateCredentialExecutor executor, ScopedCredentialCapabilityPolicy credentialPolicy,
                                 KillSwitchService killSwitch, BooleanSupplier outboundAllowed, Clock clock, String expectedIp) {
        this.accounts = accounts;
        this.credentials = credentials;
        this.executor = executor;
        this.credentialPolicy = credentialPolicy;
        this.killSwitch = killSwitch;
        this.outboundAllowed = outboundAllowed;
        this.clock = clock;
        this.expectedIp = OkxIpAddressNormalizer.normalizeLiteral(expectedIp);
    }

    public OkxDemoBalanceObservation observe(long ownerId, long accountId, long credentialId) {
        try {
            String denial = authorizationFailure(ownerId, accountId, credentialId);
            if (denial != null) {
                return unavailable(accountId, DENIED, denial);
            }
            if (!outboundAllowed.getAsBoolean()) {
                return unavailable(accountId, DENIED, "PRIVATE_OUTBOUND_DENIED");
            }
            var kill = killSwitch.snapshot();
            if (kill.status() != KillSwitchStatus.ENGAGED) {
                return unavailable(accountId, DENIED, kill.status() == KillSwitchStatus.UNKNOWN
                        ? "KILL_SWITCH_STATE_UNKNOWN" : "KILL_SWITCH_NOT_ENGAGED");
            }
            if (!readPermit.tryAcquire()) {
                return unavailable(accountId, ERROR, "RATE_LIMITED");
            }
            try {
                if (System.nanoTime() - nextRead < 0) {
                    return unavailable(accountId, ERROR, "RATE_LIMITED");
                }
                try {
                    return executor.withVerifiedDemoCredential(ownerId, accountId, credentialId, credentialPolicy.maximumProbeAge(),
                            session -> read(session, ownerId, accountId, credentialId, kill));
                } finally {
                    nextRead = System.nanoTime() + READ_COOLDOWN_NANOS;
                }
            } finally {
                readPermit.release();
            }
        } catch (OkxPrivateReadException ex) {
            return switch (ex.category()) {
                case PARTIAL_RESPONSE, MALFORMED_RESPONSE, RESPONSE_CONTRACT_MISMATCH, RESPONSE_PARSE_FAILED,
                     RESPONSE_TOO_LARGE -> unavailable(accountId, UNKNOWN, ex.category().name());
                case CREDENTIAL_UNAVAILABLE, CREDENTIAL_CONFLICT, PERMISSION_BLOCKED ->
                        unavailable(accountId, DENIED, ex.category().name());
                default -> unavailable(accountId, ERROR, ex.category().name());
            };
        } catch (RuntimeException ex) {
            // 存储或配置错误的原始异常可能含敏感参数，对外仅返回稳定分类。
            return unavailable(accountId, ERROR, "UNKNOWN");
        }
    }

    private OkxDemoBalanceObservation read(JdbcOkxPrivateCredentialExecutor.DemoReadSession session,
            long ownerId, long accountId, long credentialId, KillSwitchSnapshot expectedKill) {
        String denial = readBoundaryFailure(ownerId, accountId, credentialId, expectedKill);
        if (denial != null) {
            return unavailable(accountId, DENIED, denial);
        }
        var configuration = session.configuration(expectedIp);
        if (!configuration.complete()) {
            return unavailable(accountId, UNKNOWN, "INCOMPLETE_RESPONSE");
        }
        if (!READ_ONLY.equals(configuration.normalizedPermissions())) {
            return unavailable(accountId, DENIED, "REMOTE_PERMISSION_NOT_READ_ONLY");
        }
        if (!configuration.ipAllowlistConfigured() || configuration.ipAllowlistStatus() != OkxIpAllowlistStatus.MATCHED) {
            return unavailable(accountId, DENIED, "REMOTE_PERMISSION_IP_NOT_VERIFIED");
        }
        denial = readBoundaryFailure(ownerId, accountId, credentialId, expectedKill);
        if (denial != null) {
            return unavailable(accountId, DENIED, denial);
        }
        var balances = session.balances();
        denial = readBoundaryFailure(ownerId, accountId, credentialId, expectedKill);
        if (denial != null) {
            return unavailable(accountId, DENIED, denial);
        }
        if (!balances.complete() || balances.balances().isEmpty()
                || balances.balances().stream().anyMatch(row -> row.providerUpdatedAt().isAfter(balances.observedAt()))) {
            return unavailable(accountId, UNKNOWN, "INCOMPLETE_RESPONSE");
        }
        var rows = balances.balances().stream()
                .map(row -> new OkxDemoBalanceObservation.Balance(row.currency(), row.total().toPlainString(),
                        row.available().toPlainString(), row.frozen().toPlainString(), row.providerUpdatedAt()))
                .toList();
        return new OkxDemoBalanceObservation(accountId, AVAILABLE, balances.observedAt(), rows, null);
    }

    private String readBoundaryFailure(long ownerId, long accountId, long credentialId, KillSwitchSnapshot expected) {
        if (!outboundAllowed.getAsBoolean()) {
            return "PRIVATE_OUTBOUND_DENIED";
        }
        var current = killSwitch.snapshot();
        if (current.status() != KillSwitchStatus.ENGAGED || current.scope() != expected.scope()
                || current.version() != expected.version() || !Objects.equals(current.updatedAt(), expected.updatedAt())
                || !Objects.equals(current.source(), expected.source())) {
            return "KILL_SWITCH_CHANGED";
        }
        // 凭证可在远端响应期间撤销，发送下一步或披露余额前重新核对归属和授权。
        return authorizationFailure(ownerId, accountId, credentialId);
    }

    private String authorizationFailure(long ownerId, long accountId, long credentialId) {
        var account = accounts.findByIdForOwner(ownerId, accountId).orElse(null);
        if (account == null || !Objects.equals(account.ownerUserId(), ownerId)
                || !Objects.equals(account.exchangeAccountId(), accountId)) {
            return "ACCOUNT_NOT_FOUND";
        }
        if (!"OKX".equals(account.exchangeCode()) || !"ACTIVE".equals(account.status())) {
            return "ACCOUNT_SCOPE_MISMATCH";
        }
        if (!"SIM".equals(account.tradeEnv())) {
            return "ACCOUNT_NOT_SIM";
        }
        var credential = credentials.findByCredentialIdForOwner(ownerId, accountId, credentialId).orElse(null);
        if (credential == null || !Objects.equals(credential.exchangeAccountId(), accountId)
                || !Objects.equals(credential.credentialId(), credentialId)
                || !JdbcOkxPrivateCredentialExecutor.OKX_API_V5.equals(credential.credentialType())) {
            return "CREDENTIAL_UNAVAILABLE";
        }
        if (credential.revokedAt() != null || credential.rotatedAt() != null
                || "REVOKED".equals(credential.credentialStatus()) || "ROTATED".equals(credential.credentialStatus())) {
            return ScopedCredentialCapabilityPolicy.Reason.CREDENTIAL_REVOKED_OR_ROTATED.name();
        }
        var reference = ScopedCredentialReference.fromSummary(ownerId, "OKX_SPOT",
                ScopedCredentialCapability.PRIVATE_READONLY_DIAGNOSTIC, credential);
        var decision = credentialPolicy.evaluate(reference, clock.instant());
        return decision.reason() == null ? null : decision.reason().name();
    }
}
