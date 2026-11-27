package com.guidinglight.nexusquant.adapter.okx.privateread.transport;

import com.guidinglight.nexusquant.adapter.okx.auth.OkxIpAddressNormalizer;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxIpAllowlistStatus;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxPrivateCredentialContext;
import com.guidinglight.nexusquant.adapter.okx.auth.OkxPrivateEnvironment;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.OkxPrivateRequestSigner;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadError;
import com.guidinglight.nexusquant.adapter.okx.privateread.error.OkxPrivateReadException;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateFillSnapshot;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateOrderSnapshot;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateReadOperation;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateReadRequest;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateBalanceFact;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateFeeFact;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivatePositionFact;
import com.guidinglight.nexusquant.adapter.okx.privateread.model.OkxPrivateReadResult;
import com.guidinglight.nexusquant.adapter.okx.provider.OkxSpotEndpointGuard;
import com.guidinglight.nexusquant.adapter.okx.provider.OkxSpotProviderTransport;
import com.guidinglight.nexusquant.adapter.okx.provider.model.OkxPilotPrerequisiteRequest;
import com.guidinglight.nexusquant.adapter.okx.provider.model.OkxPilotPrerequisiteSnapshot;
import com.guidinglight.nexusquant.adapter.okx.provider.OkxSpotProviderContractDecision;
import com.guidinglight.nexusquant.adapter.okx.provider.model.OkxSpotProviderOperation;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.adapter.api.model.EndpointPolicyDecision;

import java.io.IOException;
import java.math.BigDecimal;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.nio.ByteBuffer;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Flow;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Pattern;
import java.util.Arrays;
import java.util.function.Supplier;

/**
 * OKX global host 专用 credential-scoped typed transport。
 *
 * <p>复用同一 signer、JDK client、NEVER redirect、无自动 retry、bounded response 与单并发；
 * 既有 read-only API 保持不变，受控实盘执行 capability 不带 Spring/runtime wiring。</p>
 */
public final class JdkOkxPrivateReadTransport implements OkxPrivateRealTransport {

    public static final URI GLOBAL_HOST = URI.create("https://openapi.okx.com");
    public static final int MAX_RESPONSE_BYTES = 256 * 1024;
    public static final int MAX_POSITION_FACTS = 100;
    private static final Duration DEFAULT_CONNECT_TIMEOUT = Duration.ofSeconds(2);
    private static final Duration MAX_CONNECT_TIMEOUT = Duration.ofSeconds(5);
    private static final Duration DEFAULT_REQUEST_TIMEOUT = Duration.ofSeconds(5);
    private static final Duration MAX_REQUEST_TIMEOUT = Duration.ofSeconds(10);
    private static final Duration MAX_POSITION_CLOCK_SKEW = Duration.ofSeconds(30);
    private static final Pattern CURRENCY = Pattern.compile("[A-Z0-9]{2,12}");

    private final OkxSpotEndpointGuard endpointGuard;
    private final OkxPrivateRequestSigner signer;
    private final ObjectMapper objectMapper;
    private final Clock clock;
    private final OkxPrivateHttpExchange exchange;
    private final OkxJdkRealClient realClient;
    private final Duration requestTimeout;
    private final Semaphore concurrency = new Semaphore(1, true);

    public JdkOkxPrivateReadTransport(ObjectMapper objectMapper, Clock clock) {
        this(objectMapper, clock, DEFAULT_CONNECT_TIMEOUT, DEFAULT_REQUEST_TIMEOUT);
    }

    public JdkOkxPrivateReadTransport(
            ObjectMapper objectMapper,
            Clock clock,
            Duration connectTimeout,
            Duration requestTimeout
    ) {
        this(
                objectMapper,
                clock,
                requestTimeout,
                jdkExchange(validateDuration(connectTimeout, MAX_CONNECT_TIMEOUT, "connectTimeout"))
        );
    }

    JdkOkxPrivateReadTransport(
            ObjectMapper objectMapper,
            Clock clock,
            Duration requestTimeout,
            OkxPrivateHttpExchange exchange
    ) {
        this.objectMapper = Objects.requireNonNull(objectMapper, "objectMapper must not be null");
        this.clock = Objects.requireNonNull(clock, "clock must not be null");
        this.signer = new OkxPrivateRequestSigner(clock);
        this.endpointGuard = new OkxSpotEndpointGuard();
        this.requestTimeout = validateDuration(requestTimeout, MAX_REQUEST_TIMEOUT, "requestTimeout");
        this.exchange = Objects.requireNonNull(exchange, "exchange must not be null");
        this.realClient = new OkxJdkRealClient(
                this.objectMapper, this.clock, this.signer, this.exchange, this.requestTimeout);
    }

    @Override
    public OkxPilotPrerequisiteSnapshot observePrerequisites(
            OkxPilotPrerequisiteRequest request,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        return withPermit(() -> realClient.observePrerequisites(request, credential, environment));
    }

    @Override
    public OkxSpotProviderTransport.PlaceResponse placeLimit(
            OkxSpotProviderTransport.PlaceCommand command,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        requireProviderContract(OkxSpotProviderOperation.PLACE_LIMIT);
        return withPermit(() -> realClient.placeLimit(command, credential, environment));
    }

    @Override
    public OkxSpotProviderTransport.OrderResponse queryOrder(
            OkxSpotProviderTransport.OrderCommand command,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        requireProviderContract(OkxSpotProviderOperation.QUERY_ORDER);
        return withPermit(() -> realClient.queryOrder(
                command, credential, environment, OkxSpotProviderOperation.QUERY_ORDER));
    }

    @Override
    public OkxSpotProviderTransport.CancelResponse cancelOrder(
            OkxSpotProviderTransport.CancelCommand command,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        requireProviderContract(OkxSpotProviderOperation.CANCEL_ORDER);
        return withPermit(() -> realClient.cancelOrder(command, credential, environment));
    }

    @Override
    public OkxSpotProviderTransport.OrderResponse readOrder(
            OkxSpotProviderTransport.OrderCommand command,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        requireProviderContract(OkxSpotProviderOperation.READ_ORDER);
        return withPermit(() -> realClient.queryOrder(
                command, credential, environment, OkxSpotProviderOperation.READ_ORDER));
    }

    @Override
    public OkxSpotProviderTransport.FillResponse readFills(
            OkxSpotProviderTransport.FillCommand command,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        requireProviderContract(OkxSpotProviderOperation.READ_FILLS);
        return withPermit(() -> realClient.readFills(command, credential, environment));
    }

    @Override
    public OkxSpotProviderTransport.ClockResponse readClock(OkxSpotProviderTransport.ClockCommand command) {
        requireProviderContract(OkxSpotProviderOperation.READ_CLOCK);
        return withPermit(() -> realClient.readClock(command));
    }

    @Override
    public OkxPrivateReadResult execute(
            OkxPrivateReadRequest request,
            OkxPrivateCredentialContext credential,
            OkxPrivateEnvironment environment
    ) {
        Objects.requireNonNull(environment, "environment must not be null");
        EndpointPolicyDecision decision = endpointGuard.evaluatePrivateRead(request);
        if (!decision.allowed()) {
            throw new OkxPrivateReadException(OkxPrivateReadError.PERMISSION_BLOCKED);
        }
        if (!concurrency.tryAcquire()) {
            throw new OkxPrivateReadException(OkxPrivateReadError.RATE_LIMITED);
        }
        boolean demo = isDemoBalanceRead(request.operation(), environment);
        long deadlineNanos = System.nanoTime() + requestTimeout.toNanos();
        try (OkxPrivateRequestSigner.SignedHeaders signed = signer.sign(request, credential)) {
            if (environment.simulatedTradingHeader()) {
                signed.values().put("x-simulated-trading", "1");
            }
            URI uri = GLOBAL_HOST.resolve(request.pathWithQuery());
            if (!GLOBAL_HOST.getScheme().equals(uri.getScheme())
                    || !GLOBAL_HOST.getHost().equals(uri.getHost())
                    || uri.getPort() != -1) {
                throw new OkxPrivateReadException(OkxPrivateReadError.ENVIRONMENT_MISMATCH);
            }
            OkxPrivateHttpExchange.Response response = demo
                    ? exchange.getWithinDeadline(uri, signed.values(), deadlineNanos)
                    : exchange.get(uri, signed.values(), requestTimeout);
            byte[] responseBody = response.body();
            try {
                if (response.statusCode() >= 300 && response.statusCode() < 400) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.REDIRECT_REJECTED);
                }
                if (response.statusCode() == 429) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.HTTP_RATE_LIMITED);
                }
                if (response.statusCode() == 401) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.HTTP_UNAUTHORIZED);
                }
                if (response.statusCode() == 403) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.HTTP_FORBIDDEN);
                }
                if (response.statusCode() >= 500 && response.statusCode() <= 599) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.HTTP_SERVER_ERROR);
                }
                if (response.statusCode() < 200 || response.statusCode() >= 300) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.HTTP_UNEXPECTED_STATUS);
                }
                if (responseBody == null) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.MALFORMED_RESPONSE);
                }
                if (responseBody.length > MAX_RESPONSE_BYTES) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_TOO_LARGE);
                }
                var result = parse(request, responseBody, environment);
                if (demo) {
                    OkxPrivateHttpExchange.remainingBudget(deadlineNanos);
                }
                return result;
            } finally {
                if (responseBody != null) {
                    Arrays.fill(responseBody, (byte) 0);
                }
            }
        } catch (HttpTimeoutException ex) {
            throw new OkxPrivateReadException(OkxPrivateReadError.NETWORK_TIMEOUT, ex);
        } catch (OkxPrivateReadException ex) {
            throw ex;
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new OkxPrivateReadException(OkxPrivateReadError.NETWORK_IO_ERROR, ex);
        } catch (IOException ex) {
            if (hasCause(ex, ResponseTooLargeIOException.class)) {
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_TOO_LARGE, ex);
            }
            throw new OkxPrivateReadException(OkxPrivateReadError.NETWORK_IO_ERROR, ex);
        } finally {
            concurrency.release();
        }
    }

    private OkxPrivateReadResult parse(
            OkxPrivateReadRequest request, byte[] payload, OkxPrivateEnvironment environment) {
        try {
            OkxPrivateReadOperation operation = request.operation();
            boolean demo = isDemoBalanceRead(operation, environment);
            // 重复字段或尾随 JSON 可能隐藏额外权限或余额，必须在形成事实前整体拒绝。
            boolean strict = demo || operation == OkxPrivateReadOperation.OKX_ACCOUNT_POSITIONS_READ;
            JsonNode root = strict
                    ? objectMapper.readerFor(JsonNode.class)
                            .with(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY,
                                    DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                            .readValue(payload)
                    : objectMapper.readTree(payload);
            if (strict && (root == null || !root.isObject() || !root.path("code").isTextual())) {
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_CONTRACT_MISMATCH);
            }
            String providerCode = text(root, "code");
            if (!"0".equals(providerCode)) {
                if (demo && "50101".equals(providerCode)) {
                    throw new OkxPrivateReadException(OkxPrivateReadError.ENVIRONMENT_MISMATCH);
                }
                throw new OkxPrivateReadException(providerError(providerCode));
            }
            JsonNode data = root.path("data");
            if (operation == OkxPrivateReadOperation.OKX_ACCOUNT_POSITIONS_READ) {
                return parsePositions(data);
            }
            if (!data.isArray()) {
                return result(operation, Set.of(), 0, false, List.of(), List.of());
            }
            if (request.reconciliationOperation()) {
                return parseReconciliation(request, data);
            }
            if (data.isEmpty()) {
                return result(operation, Set.of(), 0, false, List.of(), List.of());
            }
            // 两个 account schema 均预期单条；多条一律 fail-closed，避免忽略后续权限或资产数据。
            if (data.size() != 1) {
                return result(operation, Set.of(), 0, false, List.of(), List.of());
            }
            if (operation == OkxPrivateReadOperation.OKX_ACCOUNT_CONFIGURATION_READ) {
                return parseConfiguration(data.get(0), request, demo);
            }
            if (operation == OkxPrivateReadOperation.OKX_SPOT_ACCOUNT_FEE_READ) {
                return parseFee(data.get(0), request);
            }
            return parseBalance(data.get(0), request, demo);
        } catch (OkxPrivateReadException ex) {
            throw ex;
        } catch (Exception ex) {
            // Jackson cause 可能携带 raw provider body 片段，只向上传递固定内部分类。
            throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_PARSE_FAILED);
        }
    }

    private static boolean isDemoBalanceRead(OkxPrivateReadOperation operation, OkxPrivateEnvironment environment) {
        return environment == OkxPrivateEnvironment.DEMO
                && (operation == OkxPrivateReadOperation.OKX_ACCOUNT_CONFIGURATION_READ
                    || operation == OkxPrivateReadOperation.OKX_ALL_ACCOUNT_BALANCES_READ);
    }

    private OkxPrivateReadResult parseConfiguration(JsonNode row, OkxPrivateReadRequest request, boolean demo) {
        OkxPrivateReadOperation operation = request.operation();
        String permissionText = text(row, "perm");
        if (permissionText == null || permissionText.isBlank()) {
            return new OkxPrivateReadResult(operation, Set.of(), 0, false);
        }
        Set<String> permissions = new LinkedHashSet<>();
        for (String token : permissionText.split(",", demo ? -1 : 0)) {
            String normalized = token.trim().toUpperCase(Locale.ROOT).replace('-', '_');
            if (demo && normalized.isBlank()) {
                return new OkxPrivateReadResult(operation, Set.of(), 0, false);
            }
            if (!normalized.isBlank()) {
                permissions.add(demo && "READ".equals(normalized) ? "READ_ONLY" : normalized);
            }
        }
        // OKX 以空字符串表示当前 API key 未绑定 IP。这里只保留布尔事实，绝不把 allowlist 内容带出 transport。
        String ipAllowlist = text(row, "ip");
        boolean ipAllowlistConfigured = ipAllowlist != null && !ipAllowlist.isBlank();
        OkxIpAllowlistStatus ipStatus = matchExpectedIp(request.expectedIp(), ipAllowlist);
        return new OkxPrivateReadResult(
                operation,
                permissions,
                0,
                !permissions.isEmpty(),
                List.of(),
                List.of(),
                ipAllowlistConfigured,
                ipStatus,
                clock.instant(),
                text(row, "acctLv") != null && text(row, "acctLv").matches("[1-4]")
                        ? text(row, "acctLv") : null,
                List.of(),
                null
        );
    }

    private static OkxIpAllowlistStatus matchExpectedIp(String expectedIp, String providerAllowlist) {
        if (expectedIp == null) {
            return OkxIpAllowlistStatus.NOT_CHECKED;
        }
        if (providerAllowlist == null) {
            return OkxIpAllowlistStatus.UNKNOWN;
        }
        if (providerAllowlist.isBlank()) {
            return OkxIpAllowlistStatus.MISSING;
        }
        boolean matched = false;
        for (String token : providerAllowlist.split(",", -1)) {
            if (token.isBlank()) {
                return OkxIpAllowlistStatus.UNKNOWN;
            }
            final String normalized;
            try {
                normalized = OkxIpAddressNormalizer.normalizeLiteral(token);
            } catch (IllegalArgumentException ex) {
                return OkxIpAllowlistStatus.UNKNOWN;
            }
            matched |= expectedIp.equals(normalized);
        }
        return matched ? OkxIpAllowlistStatus.MATCHED : OkxIpAllowlistStatus.MISMATCHED;
    }

    private OkxPrivateReadResult parseBalance(JsonNode row, OkxPrivateReadRequest request, boolean demo) {
        OkxPrivateReadOperation operation = request.operation();
        JsonNode details = row.path("details");
        if (!details.isArray()) {
            return result(operation, Set.of(), 0, false, List.of(), List.of());
        }
        if (demo && (details.isEmpty() || details.size() > 100)) {
            return result(operation, Set.of(), 0, false, List.of(), List.of());
        }
        boolean complete = !details.isEmpty() && details.size() <= 100;
        List<OkxPrivateBalanceFact> balances = new ArrayList<>();
        Set<String> seen = new java.util.HashSet<>();
        for (JsonNode detail : details) {
            if (demo && (!detail.path("ccy").isTextual() || !detail.path("uTime").isTextual())) {
                complete = false;
                break;
            }
            String currency = text(detail, "ccy");
            BigDecimal total = balanceDecimal(detail, "cashBal", demo);
            BigDecimal available = balanceDecimal(detail, "availBal", demo);
            BigDecimal frozen = balanceDecimal(detail, "frozenBal", demo);
            Instant updatedAt = epochMillis(text(detail, "uTime"));
            if (!validCurrency(currency)
                    || (operation != OkxPrivateReadOperation.OKX_ALL_ACCOUNT_BALANCES_READ
                            && !request.currencies().contains(currency))
                    || !seen.add(currency) || total == null || available == null || frozen == null
                    || updatedAt == null || (demo && !updatedAt.isAfter(Instant.EPOCH))) {
                complete = false;
                break;
            }
            balances.add(new OkxPrivateBalanceFact(currency, total, available, frozen, updatedAt));
        }
        return new OkxPrivateReadResult(operation, Set.of(), details.size(),
                complete, List.of(), List.of(), false, OkxIpAllowlistStatus.NOT_CHECKED,
                clock.instant(), null, complete ? balances : List.of(), null);
    }

    private static BigDecimal balanceDecimal(JsonNode row, String field, boolean demo) {
        var value = text(row, field);
        // Demo 使用 OKX 十进制字符串。拒绝 JSON 浮点值和指数，避免精度损失及异常展开。
        if (demo && (!row.path(field).isTextual() || value == null || !value.matches("[0-9]{1,64}(\\.[0-9]{1,18})?"))) {
            return null;
        }
        return decimal(value);
    }

    private OkxPrivateReadResult parseFee(JsonNode row, OkxPrivateReadRequest request) {
        BigDecimal maker = decimal(text(row, "maker"));
        BigDecimal taker = decimal(text(row, "taker"));
        Instant timestamp = epochMillis(text(row, "ts"));
        String tier = text(row, "level");
        if (maker == null || taker == null || timestamp == null || tier == null
                || !tier.matches("[A-Za-z0-9_-]{1,32}")) {
            return result(request.operation(), Set.of(), 0, false, List.of(), List.of());
        }
        OkxPrivateFeeFact fee = new OkxPrivateFeeFact(
                request.instrumentId(), maker, taker, tier, timestamp);
        return new OkxPrivateReadResult(request.operation(), Set.of(), 0, true,
                List.of(), List.of(), false, OkxIpAllowlistStatus.NOT_CHECKED,
                clock.instant(), null, List.of(), fee);
    }

    private OkxPrivateReadResult parsePositions(JsonNode data) {
        if (!data.isArray()) {
            throw new OkxPrivateReadException(OkxPrivateReadError.PARTIAL_RESPONSE);
        }
        if (data.size() > MAX_POSITION_FACTS) {
            throw new OkxPrivateReadException(OkxPrivateReadError.POSITION_RESPONSE_OVER_LIMIT);
        }
        List<OkxPrivatePositionFact> positions = new ArrayList<>(data.size());
        Set<String> positionIds = new java.util.HashSet<>();
        Set<String> positionKeys = new java.util.HashSet<>();
        Map<String, Boolean> instrumentSideModes = new java.util.HashMap<>();
        Instant observedAt = clock.instant();
        for (JsonNode row : data) {
            if (!row.isObject()) {
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_CONTRACT_MISMATCH);
            }
            String positionId = positionText(row, "posId");
            String quantity = positionText(row, "pos");
            String updatedAt = positionText(row, "uTime");
            if (positionId == null || !positionId.matches("[1-9][0-9]{0,63}")
                    || !positionIds.add(positionId)
                    || quantity == null || !quantity.matches("-?(?:0|[1-9][0-9]{0,37})(?:\\.[0-9]{1,18})?")
                    || updatedAt == null || !updatedAt.matches("[1-9][0-9]{0,18}")
                    || (row.has("posCcy") && !row.path("posCcy").isTextual())) {
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_CONTRACT_MISMATCH);
            }
            String positionCurrency = positionText(row, "posCcy");
            // posCcy 只适用于 MARGIN；其他产品的空字符串转换成明确的无该字段语义。
            if (positionCurrency != null && positionCurrency.isEmpty()) positionCurrency = null;
            OkxPrivatePositionFact position;
            try {
                position = new OkxPrivatePositionFact(
                        positionText(row, "instType"), positionText(row, "instId"),
                        positionText(row, "mgnMode"), positionText(row, "posSide"),
                        new BigDecimal(quantity), positionCurrency, positionText(row, "ccy"),
                        Instant.ofEpochMilli(Long.parseLong(updatedAt)));
            } catch (RuntimeException ex) {
                // 校验异常不得把 provider 字段或 payload 带出 transport。
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_CONTRACT_MISMATCH);
            }
            String instrumentKey = position.instrumentType() + ":" + position.instrumentId()
                    + ":" + position.marginMode() + ":" + position.marginCurrency();
            Boolean priorNetMode = instrumentSideModes.putIfAbsent(instrumentKey, "net".equals(position.positionSide()));
            if (position.providerUpdatedAt().isAfter(observedAt.plus(MAX_POSITION_CLOCK_SKEW))
                    || !positionKeys.add(instrumentKey + ":" + position.positionSide())
                    || (priorNetMode != null && priorNetMode != "net".equals(position.positionSide()))) {
                throw new OkxPrivateReadException(OkxPrivateReadError.RESPONSE_CONTRACT_MISMATCH);
            }
            positions.add(position);
        }
        // 无筛选、无分页的成功空集合才表示完整无仓位；超限或任意坏行从不返回部分事实。
        return new OkxPrivateReadResult(OkxPrivateReadOperation.OKX_ACCOUNT_POSITIONS_READ, Set.of(), 0, true,
                List.of(), List.of(), false, OkxIpAllowlistStatus.NOT_CHECKED,
                observedAt, null, List.of(), null, positions);
    }

    private static String positionText(JsonNode row, String field) {
        JsonNode value = row.get(field);
        return value != null && value.isTextual() ? value.textValue() : null;
    }

    private OkxPrivateReadResult parseReconciliation(OkxPrivateReadRequest request, JsonNode data) {
        if (data.size() > request.limit()) {
            return result(request.operation(), Set.of(), 0, false, List.of(), List.of());
        }
        boolean complete = data.size() < request.limit();
        if (request.operation() == OkxPrivateReadOperation.OKX_SPOT_RECENT_FILLS_READ) {
            List<OkxPrivateFillSnapshot> fills = new ArrayList<>();
            for (JsonNode row : data) {
                OkxPrivateFillSnapshot parsed = parseFill(row, request);
                if (parsed == null) return result(request.operation(), Set.of(), 0, false, List.of(), List.of());
                fills.add(parsed);
            }
            return result(request.operation(), Set.of(), 0, complete, List.of(), fills);
        }
        List<OkxPrivateOrderSnapshot> orders = new ArrayList<>();
        for (JsonNode row : data) {
            OkxPrivateOrderSnapshot parsed = parseOrder(row, request);
            if (parsed == null) return result(request.operation(), Set.of(), 0, false, List.of(), List.of());
            orders.add(parsed);
        }
        return result(request.operation(), Set.of(), 0, complete, orders, List.of());
    }

    private OkxPrivateOrderSnapshot parseOrder(JsonNode row, OkxPrivateReadRequest request) {
        String orderId = text(row, "ordId");
        String clientOrderId = blankToNull(text(row, "clOrdId"));
        String instrumentId = text(row, "instId");
        String instrumentType = text(row, "instType");
        String side = lower(text(row, "side"));
        String orderType = lower(text(row, "ordType"));
        String state = lower(text(row, "state"));
        String rawPrice = text(row, "px");
        BigDecimal price = optionalDecimal(rawPrice);
        BigDecimal quantity = decimal(text(row, "sz"));
        BigDecimal filled = decimal(text(row, "accFillSz"));
        if (blankToNull(orderId) == null
                || !"SPOT".equals(instrumentType)
                || (request.instrumentId() == null
                        ? request.operation() != OkxPrivateReadOperation.OKX_ALL_SPOT_OPEN_ORDERS_READ
                            || instrumentId == null || !instrumentId.matches("[A-Z0-9]{2,12}-[A-Z0-9]{2,12}")
                        : !request.instrumentId().equals(instrumentId))
                || !Set.of("buy", "sell").contains(side)
                || orderType == null || state == null
                || (rawPrice != null && !rawPrice.isBlank() && price == null)
                || (price != null && price.signum() < 0)
                || quantity == null || quantity.signum() < 0
                || filled == null || filled.signum() < 0) {
            return null;
        }
        return new OkxPrivateOrderSnapshot(
                orderId, clientOrderId, instrumentId, side, orderType, price, quantity, filled, state,
                clock.instant(), request.operation()
        );
    }

    private OkxPrivateFillSnapshot parseFill(JsonNode row, OkxPrivateReadRequest request) {
        String orderId = text(row, "ordId");
        String clientOrderId = blankToNull(text(row, "clOrdId"));
        String tradeId = text(row, "tradeId");
        String instrumentId = text(row, "instId");
        String instrumentType = text(row, "instType");
        BigDecimal price = decimal(text(row, "fillPx"));
        BigDecimal quantity = decimal(text(row, "fillSz"));
        Instant fillTime = epochMillis(text(row, "fillTime"));
        if (blankToNull(orderId) == null || blankToNull(tradeId) == null
                || !"SPOT".equals(instrumentType)
                || !request.instrumentId().equals(instrumentId)
                || price == null || price.signum() < 0
                || quantity == null || quantity.signum() < 0
                || fillTime == null) {
            return null;
        }
        return new OkxPrivateFillSnapshot(
                orderId, clientOrderId, tradeId, instrumentId, price, quantity, fillTime, clock.instant()
        );
    }

    private OkxPrivateReadResult result(
            OkxPrivateReadOperation operation,
            Set<String> permissions,
            int assetCount,
            boolean complete,
            List<OkxPrivateOrderSnapshot> orders,
            List<OkxPrivateFillSnapshot> fills
    ) {
        return new OkxPrivateReadResult(operation, permissions, assetCount, complete, orders, fills, clock.instant());
    }

    private static OkxPrivateReadError providerError(String code) {
        return switch (code == null ? "" : code) {
            case "50011" -> OkxPrivateReadError.HTTP_RATE_LIMITED;
            case "50105", "50111" -> OkxPrivateReadError.OKX_AUTHENTICATION_FAILED;
            case "50113" -> OkxPrivateReadError.OKX_SIGNATURE_INVALID;
            case "50102" -> OkxPrivateReadError.OKX_TIMESTAMP_INVALID;
            case "50110", "50035" -> OkxPrivateReadError.OKX_IP_NOT_ALLOWED;
            case "50120" -> OkxPrivateReadError.OKX_PERMISSION_DENIED;
            default -> OkxPrivateReadError.OKX_BUSINESS_REJECTED;
        };
    }

    static OkxPrivateHttpExchange jdkExchange(Duration connectTimeout) {
        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(connectTimeout)
                .followRedirects(HttpClient.Redirect.NEVER)
                .build();
        return new OkxPrivateHttpExchange() {
            @Override
            public Response getWithinDeadline(URI uri, Map<String, String> headers, long deadlineNanos)
                    throws IOException, InterruptedException {
                var request = HttpRequest.newBuilder(uri).timeout(OkxPrivateHttpExchange.remainingBudget(deadlineNanos)).GET();
                headers.forEach(request::header);
                return sendWithinDeadline(client, request.build(), deadlineNanos);
            }

            @Override
            public Response get(URI uri, Map<String, String> headers, Duration timeout)
                    throws IOException, InterruptedException {
                return get(uri, headers, timeout, MAX_RESPONSE_BYTES);
            }

            @Override
            public Response get(
                    URI uri,
                    Map<String, String> headers,
                    Duration timeout,
                    int maximumResponseBytes
            ) throws IOException, InterruptedException {
                return send(client, HttpRequest.newBuilder(uri).timeout(timeout).GET(), headers,
                        maximumResponseBytes);
            }

            @Override
            public Response post(
                    URI uri,
                    Map<String, String> headers,
                    byte[] body,
                    Duration timeout,
                    int maximumResponseBytes
            ) throws IOException, InterruptedException {
                HttpRequest.Builder builder = HttpRequest.newBuilder(uri).timeout(timeout)
                        .POST(HttpRequest.BodyPublishers.ofByteArray(body));
                return send(client, builder, headers, maximumResponseBytes);
            }
        };
    }

    private static OkxPrivateHttpExchange.Response send(
            HttpClient client,
            HttpRequest.Builder builder,
            Map<String, String> headers,
            int maximumResponseBytes
    ) throws IOException, InterruptedException {
        if (maximumResponseBytes <= 0 || maximumResponseBytes > MAX_RESPONSE_BYTES) {
            throw new OkxPrivateHttpExchange.ResponseLimitExceededIOException();
        }
        headers.forEach(builder::header);
        HttpResponse<byte[]> response = client.send(
                builder.build(), ignored -> new LimitedBodySubscriber(maximumResponseBytes));
        return new OkxPrivateHttpExchange.Response(response.statusCode(), response.body());
    }

    private static OkxPrivateHttpExchange.Response sendWithinDeadline(
            HttpClient client, HttpRequest request, long deadlineNanos
    ) throws IOException, InterruptedException {
        OkxPrivateHttpExchange.remainingBudget(deadlineNanos);
        var subscriber = new LimitedBodySubscriber(MAX_RESPONSE_BYTES);
        // JDK 请求超时只覆盖到响应头，消费响应体也必须使用同一个截止时间。
        var exchange = client.sendAsync(request, ignored -> subscriber);
        try {
            var response = exchange.get(OkxPrivateHttpExchange.remainingBudget(deadlineNanos).toNanos(), TimeUnit.NANOSECONDS);
            return new OkxPrivateHttpExchange.Response(response.statusCode(), response.body());
        } catch (TimeoutException | HttpTimeoutException ex) {
            exchange.cancel(true);
            subscriber.cancel();
            throw new HttpTimeoutException("OKX request deadline exceeded");
        } catch (InterruptedException ex) {
            exchange.cancel(true);
            subscriber.cancel();
            throw ex;
        } catch (ExecutionException ex) {
            subscriber.cancel();
            if (ex.getCause() instanceof IOException failure) {
                throw failure;
            }
            throw new IOException("OKX request failed", ex.getCause());
        }
    }

    private <T> T withPermit(Supplier<T> operation) {
        if (!concurrency.tryAcquire()) {
            throw new OkxPrivateReadException(OkxPrivateReadError.RATE_LIMITED);
        }
        try {
            return operation.get();
        } finally {
            concurrency.release();
        }
    }

    private void requireProviderContract(OkxSpotProviderOperation operation) {
        OkxSpotProviderContractDecision decision = endpointGuard.evaluateProviderContract(operation);
        if (!decision.contractAllowed() || decision.runtimeAuthorized() || decision.tradingAuthorized()) {
            throw new IllegalStateException("OKX provider operation is outside the typed contract");
        }
    }

    private static boolean hasCause(Throwable throwable, Class<? extends Throwable> type) {
        Throwable current = throwable;
        while (current != null) {
            if (type.isInstance(current)) {
                return true;
            }
            current = current.getCause();
        }
        return false;
    }

    private static Duration validateDuration(Duration value, Duration max, String field) {
        Objects.requireNonNull(value, field + " must not be null");
        if (value.isZero() || value.isNegative() || value.compareTo(max) > 0) {
            throw new IllegalArgumentException(field + " exceeds the security boundary");
        }
        return value;
    }

    private static String text(JsonNode node, String field) {
        JsonNode value = node == null ? null : node.get(field);
        return value == null || value.isNull() ? null : value.asText();
    }

    private static boolean validCurrency(String value) {
        return value != null && CURRENCY.matcher(value).matches();
    }

    private static boolean validDecimal(String value) {
        if (value == null || value.isBlank()) {
            return false;
        }
        try {
            new BigDecimal(value);
            return true;
        } catch (NumberFormatException ex) {
            return false;
        }
    }

    private static boolean validTimestamp(String value) {
        if (value == null || value.isBlank()) {
            return false;
        }
        try {
            Long.parseLong(value);
            return true;
        } catch (NumberFormatException ex) {
            return false;
        }
    }

    private static BigDecimal decimal(String value) {
        if (value == null || value.isBlank()) return null;
        try {
            return new BigDecimal(value);
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private static BigDecimal optionalDecimal(String value) {
        return value == null || value.isBlank() ? null : decimal(value);
    }

    private static Instant epochMillis(String value) {
        try {
            return value == null || value.isBlank() ? null : Instant.ofEpochMilli(Long.parseLong(value));
        } catch (RuntimeException ex) {
            return null;
        }
    }

    private static String lower(String value) {
        return value == null || value.isBlank() ? null : value.trim().toLowerCase(Locale.ROOT);
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }

    /**
     * 接收过程中即执行 byte cap；超限后取消 subscription，避免先无界缓冲再检查。
     */
    static final class LimitedBodySubscriber implements HttpResponse.BodySubscriber<byte[]> {
        private final int limit;
        private final byte[] buffer;
        private final CompletableFuture<byte[]> body = new CompletableFuture<>();
        private Flow.Subscription subscription;
        private int received;

        LimitedBodySubscriber(int limit) {
            this.limit = limit;
            this.buffer = new byte[limit];
        }

        @Override
        public CompletionStage<byte[]> getBody() {
            return body;
        }

        @Override
        public synchronized void onSubscribe(Flow.Subscription subscription) {
            if (body.isDone()) {
                subscription.cancel();
                return;
            }
            this.subscription = subscription;
            subscription.request(1);
        }

        @Override
        public synchronized void onNext(List<ByteBuffer> buffers) {
            if (body.isDone()) {
                return;
            }
            try {
                for (ByteBuffer buffer : buffers) {
                    int size = buffer.remaining();
                    if (received > limit - size) {
                        subscription.cancel();
                        Arrays.fill(this.buffer, (byte) 0);
                        body.completeExceptionally(new ResponseTooLargeIOException());
                        return;
                    }
                    int offset = received;
                    received += size;
                    buffer.get(this.buffer, offset, size);
                }
                subscription.request(1);
            } catch (RuntimeException ex) {
                subscription.cancel();
                Arrays.fill(buffer, (byte) 0);
                body.completeExceptionally(ex);
            }
        }

        @Override
        public synchronized void onError(Throwable throwable) {
            Arrays.fill(buffer, (byte) 0);
            body.completeExceptionally(throwable);
        }

        @Override
        public synchronized void onComplete() {
            if (body.isDone()) {
                return;
            }
            byte[] result = Arrays.copyOf(buffer, received);
            Arrays.fill(buffer, (byte) 0);
            body.complete(result);
        }

        void cancel() {
            Flow.Subscription active;
            synchronized (this) {
                Arrays.fill(buffer, (byte) 0);
                if (body.isDone() && !body.isCompletedExceptionally()) {
                    Arrays.fill(body.join(), (byte) 0);
                } else {
                    body.cancel(false);
                }
                active = subscription;
            }
            if (active != null) {
                active.cancel();
            }
        }
    }

    static final class ResponseTooLargeIOException extends IOException {
        private ResponseTooLargeIOException() {
            super("response exceeded configured byte limit");
        }
    }
}
