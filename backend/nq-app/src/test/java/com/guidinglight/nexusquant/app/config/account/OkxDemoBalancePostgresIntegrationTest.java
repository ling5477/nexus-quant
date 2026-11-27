package com.guidinglight.nexusquant.app.config.account;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountCredentialRepository;
import com.guidinglight.nexusquant.account.domain.port.ExchangeAccountRepository;
import com.guidinglight.nexusquant.account.infra.okx.readonly.JdbcOkxPrivateCredentialExecutor;
import com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceObservation;
import com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceService;
import com.guidinglight.nexusquant.account.infra.probe.OkxRealReadonlyPermissionProbePort;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.LoopbackOkxDemoFixture;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.LoopbackOkxDemoFixture.Call;
import com.guidinglight.nexusquant.adapter.okx.privateread.transport.LoopbackOkxDemoFixture.Reply;
import com.guidinglight.nexusquant.app.NexusQuantApplication;
import com.guidinglight.nexusquant.app.config.auth.SecurityRuntimeProperties;
import com.guidinglight.nexusquant.app.smoke.TenantIsolationTestDatabase;
import com.guidinglight.nexusquant.auth.application.command.SeedUserCommand;
import com.guidinglight.nexusquant.auth.infra.jdbc.JdbcAuthUserRepository;
import com.guidinglight.nexusquant.common.tenant.TenantContext;
import com.guidinglight.nexusquant.common.tenant.TenantId;
import com.guidinglight.nexusquant.common.tenant.TenantIdentity;
import com.guidinglight.nexusquant.common.tenant.TenantKind;
import com.guidinglight.nexusquant.livecontrol.deployment.policy.ScopedCredentialCapabilityPolicy;
import com.guidinglight.nexusquant.risk.service.KillSwitchService;
import com.guidinglight.nexusquant.tenant.infra.jdbc.TenantTransactionManager;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Timestamp;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;
import java.util.function.Supplier;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.env.YamlPropertySourceLoader;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.core.env.Environment;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.support.TransactionTemplate;

import static com.guidinglight.nexusquant.adapter.okx.privateread.transport.LoopbackOkxDemoFixture.*;
import static org.junit.jupiter.api.Assertions.*;

@EnabledIfSystemProperty(named = "nq.okx.demo.pg.required", matches = "true")
@ActiveProfiles({"local", "okx-demo-balance-readonly"})
@SpringBootTest(classes = {NexusQuantApplication.class, OkxDemoBalancePostgresIntegrationTest.LocalUpstream.class},
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
            "spring.flyway.enabled=false", "server.address=127.0.0.1",
            "nq.instrument.catalog-sync.enabled=false", "nq.okx.recovery.enabled=false",
            "nq.okx.ws.enabled=false", "nq.binance.ws.enabled=false",
            "nq.account.performance.sampling-enabled=false", "nq.validation-operations.scheduler.enabled=false",
            "nq.env-safety.no-outbound=false", "nq.env-safety.ci=false",
            "nq.okx.demo-balance.enabled=true", "nq.okx.demo-balance.expected-ip=" + IP,
            "nq.okx.demo-balance.permission-probe.enabled=true"
        })
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_CLASS)
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
@ExtendWith(OutputCaptureExtension.class)
class OkxDemoBalancePostgresIntegrationTest {
    private static final String OWNER = "demo-balance-owner";
    private static final String OTHER = "demo-balance-other";
    private static final String MASTER_KEY = "synthetic-demo-fixture-master-key";
    private static final String PAYLOAD = "{\"apiKey\":\"%s\",\"secretKey\":\"%s\",\"passphrase\":\"%s\"}"
            .formatted(KEY, SECRET, PASSPHRASE);
    private static final List<String> TABLES = List.of(
            "exchange_accounts", "exchange_account_credentials", "credential_audit_logs", "accounts",
            "orders", "trades", "ledger_entries", "ledger_events", "positions", "account_snapshots",
            "paper_trading_orders", "paper_trading_trades", "kill_switch_states");
    private static TenantIsolationTestDatabase db;
    private static LoopbackOkxDemoFixture fake;

    @LocalServerPort int port;
    @Autowired ExchangeAccountRepository accounts;
    @Autowired ExchangeAccountCredentialRepository credentials;
    @Autowired KillSwitchService kill;
    @Autowired ObjectMapper mapper;
    private TenantIdentity owner;
    private TenantIdentity demoTenant;
    private long account, credential, secondary, secondaryCredential, live, foreign;

    @DynamicPropertySource
    static void setup(DynamicPropertyRegistry registry) throws Exception {
        db = TenantIsolationTestDatabase.create(null);
        var localConfig = new StandardEnvironment();
        for (var propertySource : new YamlPropertySourceLoader()
                .load("local-fixture", new ClassPathResource("application-local.yml"))) {
            localConfig.getPropertySources().addLast(propertySource);
        }
        var users = new JdbcAuthUserRepository(db.admin);
        for (var user : Binder.get(localConfig).bind("nq.security", SecurityRuntimeProperties.class).get().getUsers()) {
            users.upsertSeedUser(new SeedUserCommand(user.getUsername(), user.getPasswordHash(),
                    List.copyOf(user.getRoles()), user.isEnabled()));
        }
        fake = new LoopbackOkxDemoFixture();
        registry.add("spring.datasource.url", db::url);
        registry.add("spring.datasource.username", () -> db.runtime);
        registry.add("spring.datasource.password", () -> db.runtimePassword);
        registry.add("nq.account.credentials.master-key", () -> MASTER_KEY);
    }

    @BeforeAll
    void seed() {
        assertEquals("58", db.admin.queryForObject(
                "SELECT version FROM flyway_schema_history WHERE success ORDER BY installed_rank DESC LIMIT 1", String.class));
        assertEquals("ENGAGED", kill.snapshot().status().name());
        assertCalls();
        owner = local(db.user(OWNER, "ADMIN", "OPERATOR", "VIEWER"));
        var other = local(db.user(OTHER, "OPERATOR", "VIEWER"));
        var tenantId = new TenantId(UUID.randomUUID());
        long publicUser = db.user("demo-balance-public", "DEMO_USER");
        db.admin.update("INSERT INTO tenants(tenant_id,tenant_code,tenant_name,tenant_kind) VALUES(?,'BALANCE_DEMO','Demo','DEMO')",
                tenantId.value());
        db.admin.update("INSERT INTO tenant_memberships(tenant_id,user_id,membership_kind,membership_role) VALUES(?,?,'DEMO','DEMO_USER')",
                tenantId.value(), publicUser);
        demoTenant = new TenantIdentity(tenantId, "BALANCE_DEMO", TenantKind.DEMO, publicUser);
        account = createAccount(owner, "SIM", "OKX-Demo-Primary");
        secondary = createAccount(owner, "SIM", "OKX-Demo-Secondary");
        live = createAccount(owner, "LIVE", "OKX-Live-Excluded");
        foreign = createAccount(other, "SIM", "OKX-Other-Owner");
        credential = createCredential(account);
        secondaryCredential = createCredential(secondary);
    }

    @BeforeEach void reset() { fake.clear(); }

    @AfterAll
    void close() throws Exception {
        try { if (fake != null) fake.close(); }
        finally { if (db != null) db.close(); }
    }

    @Test
    void authenticatedOwnerGetsExactStringsWithoutBusinessWritesOrCredentialLeak(CapturedOutput logs) throws Exception {
        var before = businessState();
        var response = get(account, credential, login(OWNER));
        assertEquals(200, response.statusCode());
        assertEquals("no-store", response.headers().firstValue("Cache-Control").orElseThrow());
        var body = mapper.readTree(response.body());
        assertEquals(account, body.path("exchangeAccountId").asLong());
        assertEquals("OKX", body.path("exchangeCode").asText());
        assertEquals("SIM", body.path("tradeEnv").asText());
        assertEquals("DEMO", body.path("venueEnvironment").asText());
        assertEquals("OKX_DEMO_ACCOUNT_BALANCE", body.path("source").asText());
        assertEquals("AVAILABLE", body.path("status").asText(), response.body());
        assertTrue(body.path("balances").get(0).path("total").isTextual());
        assertEquals(EXACT_TOTAL, body.path("balances").get(0).path("total").asText());
        assertEquals("0.0000", body.path("balances").get(1).path("available").asText());
        assertTrue(body.path("balances").get(1).path("providerUpdatedAt").isTextual());
        assertEquals(before, businessState());
        assertCalls(CONFIG, BALANCE);
        for (String marker : List.of(KEY, SECRET, PASSPHRASE, "OK-ACCESS-SIGN", "privateIgnoredValue",
                "encryptedPayload", "rawProviderResponse", IP)) {
            assertFalse(response.body().contains(marker), "余额响应含私有字段");
            assertFalse(logs.getAll().contains(marker), "应用日志含私有字段");
        }
    }

    @Test
    void authorizationRejectsForeignOwnerTenantCredentialAndLiveBeforeNetwork() throws Exception {
        var before = businessState();
        String own = login(OWNER);
        String other = login(OTHER);
        var hidden = get(account, credential, other);
        var missing = get(Long.MAX_VALUE, credential, other);
        assertEquals(404, hidden.statusCode());
        assertEquals(404, missing.statusCode());
        assertEquals(reason(missing), reason(hidden));
        assertEquals(404, get(foreign, credential, own).statusCode());
        assertEquals("CREDENTIAL_UNAVAILABLE", reason(get(account, secondaryCredential, own)));
        assertEquals("ACCOUNT_NOT_SIM", reason(get(live, credential, own)));
        assertEquals(401, request("GET", endpoint(account, credential), null, null).statusCode());
        assertEquals(405, request("HEAD", endpoint(account, credential), own, null).statusCode());
        assertEquals(403, get(account, credential, login("demo-balance-public")).statusCode());
        assertEquals("ACCOUNT_NOT_FOUND", as(demoTenant,
                () -> reader(() -> true).observe(owner.userId(), account, credential)).reason());
        assertEquals(before, businessState());
        assertCalls();
    }

    @Test
    void outboundLifecycleAndLocalPermissionAreCheckedBeforeNetwork() {
        assertEquals("PRIVATE_OUTBOUND_DENIED", read(() -> false).reason());
        setKill("DISENGAGED");
        try { assertEquals("KILL_SWITCH_NOT_ENGAGED", read(() -> true).reason()); }
        finally { setKill("ENGAGED"); }
        setPermission("TRADE");
        try { assertEquals("REMOTE_PERMISSION_NOT_READ_ONLY", read(() -> true).reason()); }
        finally { setPermission("READ_ONLY"); }
        db.admin.update("UPDATE exchange_account_credentials SET revoked_at=now(), credential_status='REVOKED', is_active=false WHERE credential_id=?", credential);
        try { assertEquals("CREDENTIAL_REVOKED_OR_ROTATED", read(() -> true).reason()); }
        finally {
            db.admin.update("UPDATE exchange_account_credentials SET revoked_at=null, credential_status='ACTIVE', is_active=true WHERE credential_id=?", credential);
        }
        assertCalls();
    }

    @Test
    void demoJitUsesItsPostgresClockAndRejectsExpiredProofBeforeDecryption() {
        // 独立数据库内仅为该运行角色、该测试事务提供可推进的时钟。
        db.admin.execute("CREATE SCHEMA demo_balance_test_clock");
        db.admin.execute("""
                CREATE FUNCTION demo_balance_test_clock.clock_timestamp() RETURNS timestamptz
                LANGUAGE sql VOLATILE AS 'SELECT current_setting(''nq.demo_jit_test_time'')::timestamptz'
                """);
        db.admin.execute("GRANT USAGE ON SCHEMA demo_balance_test_clock TO " + db.runtime);
        var atLimit = Instant.now().truncatedTo(ChronoUnit.MILLIS);
        var pastLimit = atLimit.plusMillis(1);
        var originalProof = db.admin.queryForObject(
                "SELECT last_permission_probe_at FROM exchange_account_credentials WHERE credential_id=?", Timestamp.class, credential);
        db.admin.update("UPDATE exchange_account_credentials SET last_permission_probe_at=? WHERE credential_id=?",
                Timestamp.from(atLimit.minusSeconds(3600)), credential);
        try {
            var before = businessState();
            var decryptRows = new ArrayList<Integer>();
            var atBoundary = readWithJitClock(atLimit, atLimit, decryptRows);
            assertEquals(OkxDemoBalanceObservation.Status.AVAILABLE, atBoundary.status(), atBoundary.reason());
            assertEquals(List.of(1), decryptRows);
            assertCalls(CONFIG, BALANCE);

            fake.clear();
            decryptRows.clear();
            var staleAtInitialCheck = readWithJitClock(pastLimit, pastLimit, decryptRows);
            assertDeniedWithoutBalance(staleAtInitialCheck, "PERMISSION_PROBE_STALE");
            assertTrue(decryptRows.isEmpty());
            assertCalls();

            var expiredBeforeDecrypt = readWithJitClock(atLimit, pastLimit, decryptRows);
            assertDeniedWithoutBalance(expiredBeforeDecrypt, "PERMISSION_BLOCKED");
            assertEquals(List.of(0), decryptRows, "PG 解密查询必须返回零行且不得尝试另一条凭证");
            assertCalls();
            assertEquals(before, businessState());
        } finally {
            db.admin.update("UPDATE exchange_account_credentials SET last_permission_probe_at=? WHERE credential_id=?",
                    originalProof, credential);
        }
    }

    private OkxDemoBalanceObservation readWithJitClock(Instant initial, Instant decryptTime, List<Integer> decryptRows) {
        var tenantJdbc = db.jdbc();
        var checkpoint = new JdbcTemplate() {
            @Override public <T> T queryForObject(String sql, Class<T> type, Object... args) {
                return tenantJdbc.queryForObject(sql, type, args);
            }

            @Override public <T> List<T> queryForList(String sql, Class<T> type, Object... args) {
                assertTrue(sql.contains("pgp_sym_decrypt("));
                assertEquals(initial, tenantJdbc.queryForObject("SELECT clock_timestamp()", Timestamp.class).toInstant());
                setJitClock(tenantJdbc, decryptTime);
                var rows = tenantJdbc.queryForList(sql, type, args);
                decryptRows.add(rows.size());
                return rows;
            }
        };
        var transaction = new TransactionTemplate(new TenantTransactionManager(db.runtimeDataSource()));
        return as(owner, () -> transaction.execute(status -> {
            tenantJdbc.execute("SET LOCAL search_path TO demo_balance_test_clock, pg_catalog, public");
            setJitClock(tenantJdbc, initial);
            var clock = Clock.fixed(initial, ZoneOffset.UTC);
            var executor = new JdbcOkxPrivateCredentialExecutor(checkpoint, mapper, MASTER_KEY,
                    fake.transport(mapper, clock, Duration.ofSeconds(2)));
            var service = new OkxDemoBalanceService(accounts, credentials, executor,
                    new ScopedCredentialCapabilityPolicy(Duration.ofHours(1)), kill, () -> true, clock, IP);
            return service.observe(owner.userId(), account, credential);
        }));
    }

    private static void setJitClock(JdbcTemplate jdbc, Instant now) {
        jdbc.queryForObject("SELECT set_config('nq.demo_jit_test_time', ?, true)", String.class, now.toString());
    }

    private static void assertDeniedWithoutBalance(OkxDemoBalanceObservation observation, String reason) {
        assertEquals(OkxDemoBalanceObservation.Status.DENIED, observation.status());
        assertEquals(reason, observation.reason());
        assertTrue(observation.balances().isEmpty());
        assertNull(observation.observedAt());
    }

    @Test
    void killChangeAfterConfigPreventsBalanceAndPermissionChangePreventsDisclosure() {
        fake.configuration = new Reply(200, CONFIG_JSON, () -> setKill("ENGAGED"));
        assertEquals("KILL_SWITCH_CHANGED", read(() -> true).reason());
        assertCalls(CONFIG);
        fake.clear();
        fake.balance = new Reply(200, BALANCE_JSON, () -> setPermission("TRADE"));
        try {
            var observation = read(() -> true);
            assertEquals("REMOTE_PERMISSION_NOT_READ_ONLY", observation.reason());
            assertTrue(observation.balances().isEmpty());
        } finally {
            setPermission("READ_ONLY");
        }
        assertCalls(CONFIG, BALANCE);
    }

    @ParameterizedTest
    @CsvSource({"'read,trade',203.0.113.8,REMOTE_PERMISSION_NOT_READ_ONLY",
                "read,203.0.113.9,REMOTE_PERMISSION_IP_NOT_VERIFIED",
                "'read,',203.0.113.8,INCOMPLETE_RESPONSE"})
    void currentRemotePermissionAndIpAreRequired(String permission, String ip, String reason) {
        fake.configuration = new Reply(200,
                "{\"code\":\"0\",\"data\":[{\"perm\":\"%s\",\"ip\":\"%s\"}]}".formatted(permission, ip));
        assertEquals(reason, read(() -> true).reason());
        assertCalls(CONFIG);
    }

    @ParameterizedTest
    @CsvSource({"401,HTTP_UNAUTHORIZED", "403,HTTP_FORBIDDEN", "429,HTTP_RATE_LIMITED"})
    void providerFailuresAreSanitized(int status, String reason) {
        fake.balance = new Reply(status, SECRET);
        var result = read(() -> true);
        assertEquals(reason, result.reason());
        assertTrue(result.balances().isEmpty());
        assertCalls(CONFIG, BALANCE);
    }

    @Test
    void timesOutWithoutFallback() {
        fake.balance = new Reply(200, BALANCE_JSON, () -> {
            try { TimeUnit.SECONDS.sleep(3); }
            catch (InterruptedException ex) { Thread.currentThread().interrupt(); }
        });
        assertEquals("NETWORK_TIMEOUT", read(() -> true).reason());
        assertCalls(CONFIG, BALANCE);
    }

    @Test
    void bodyDeadlineCancelsLoopbackIoClearsCredentialAndAllowsAnotherRead() throws Exception {
        var before = businessState();
        var service = reader(() -> true);
        var slowBody = new ChunkedBody(Duration.ofMillis(300));
        fake.balance = new Reply(200, BALANCE_JSON + " ".repeat(16 * 1024), slowBody);
        var timedOut = as(owner, () -> service.observe(owner.userId(), account, credential));
        assertEquals(OkxDemoBalanceObservation.Status.ERROR, timedOut.status());
        assertEquals("NETWORK_TIMEOUT", timedOut.reason());
        assertNull(timedOut.observedAt());
        assertTrue(timedOut.balances().isEmpty());
        assertTrue(slowBody.firstChunkSent(), "必须已经发送响应头和首块");
        assertTrue(slowBody.peerDisconnected(), "服务端下一次写入必须观察到客户端取消");
        assertTrue(fake.allCredentialBuffersCleared());
        assertCalls(CONFIG, BALANCE);
        assertEquals(before, businessState());

        TimeUnit.MILLISECONDS.sleep(1100);
        var completeBody = new ChunkedBody(Duration.ofMillis(10));
        fake.balance = new Reply(200, BALANCE_JSON + " ".repeat(2048), completeBody);
        var recovered = as(owner, () -> service.observe(owner.userId(), account, credential));
        assertEquals(OkxDemoBalanceObservation.Status.AVAILABLE, recovered.status(), recovered.reason());
        assertEquals(EXACT_TOTAL, recovered.balances().getFirst().total());
        assertTrue(completeBody.firstChunkSent());
        assertFalse(completeBody.peerDisconnected());
        assertTrue(fake.allCredentialBuffersCleared());
        assertCalls(CONFIG, BALANCE, CONFIG, BALANCE);
        assertEquals(before, businessState());
        assertEquals("ENGAGED", kill.snapshot().status().name());
    }

    @Test
    void refusesOversizedChunkedBalanceWithoutPublishingFacts() {
        var before = businessState();
        var chunks = new ChunkedBody(Duration.ZERO);
        fake.balance = new Reply(200, BALANCE_JSON + " ".repeat(257 * 1024), chunks);
        var result = read(() -> true);
        assertEquals(OkxDemoBalanceObservation.Status.UNKNOWN, result.status(), result.reason());
        assertEquals("RESPONSE_TOO_LARGE", result.reason());
        assertNull(result.observedAt());
        assertTrue(result.balances().isEmpty());
        assertTrue(fake.allCredentialBuffersCleared());
        assertCalls(CONFIG, BALANCE);
        assertEquals(before, businessState());
    }

    @Test
    void rejectsWrongJsonTypesWithoutPublishingAnyRow() {
        var before = businessState();
        var valid = """
                {"ccy":"USDT","cashBal":"1.00","availBal":"1.00","frozenBal":"0","uTime":"1750000000000"}
                """;
        var btc = valid.replace("USDT", "BTC");
        var badCurrency = btc.replace("\"BTC\"", "42");
        var badTime = btc.replace("\"1750000000000\"", "123456");
        for (String details : List.of(badCurrency, badTime, valid + "," + badCurrency, valid + "," + badTime)) {
            fake.clear();
            fake.balance = new Reply(200, "{\"code\":\"0\",\"data\":[{\"details\":[" + details + "]}]}");
            var result = read(() -> true);
            assertEquals(OkxDemoBalanceObservation.Status.UNKNOWN, result.status(), result.reason());
            assertEquals("INCOMPLETE_RESPONSE", result.reason());
            assertTrue(result.balances().isEmpty());
            assertNull(result.observedAt());
            assertCalls(CONFIG, BALANCE);
            assertEquals(before, businessState());
        }
        fake.clear();
        fake.balance = new Reply(200, "{\"code\":\"0\",\"data\":[{\"details\":[" + valid + "]}]}");
        var result = read(() -> true);
        assertEquals(OkxDemoBalanceObservation.Status.AVAILABLE, result.status(), result.reason());
        assertEquals("1.00", result.balances().getFirst().total());
        assertCalls(CONFIG, BALANCE);
        assertEquals(before, businessState());
    }

    @Test
    void incompleteDuplicateAndImpreciseBalancesAreNeverProjectedAsZero() {
        for (String body : List.of(
                "{\"code\":\"0\",\"data\":[{\"details\":[]}]}",
                BALANCE_JSON.replace("\"ccy\":\"BTC\"", "\"ccy\":\"USDT\""),
                BALANCE_JSON.replace("\"frozenBal\":\"0\",", ""),
                BALANCE_JSON.replace("\"cashBal\":\"0\"", "\"cashBal\":0.000001"),
                BALANCE_JSON.replace("\"cashBal\":\"0\"", "\"cashBal\":\"1e100000000\""),
                BALANCE_JSON.replace("\"cashBal\":\"0\"", "\"cashBal\":\"1\",\"cashBal\":\"0\""))) {
            fake.clear();
            fake.balance = new Reply(200, body);
            var result = read(() -> true);
            assertEquals(OkxDemoBalanceObservation.Status.UNKNOWN, result.status(), result.reason());
            assertTrue(result.balances().isEmpty());
            assertCalls(CONFIG, BALANCE);
        }
    }

    @Test
    void existingManualPermissionProbeUsesOnlyDemoConfig() throws Exception {
        var response = request("POST", "/api/exchange-accounts/" + account + "/credentials/" + credential + "/permission-probe",
                login(OWNER), """
                {"reason":"synthetic permission fixture","paperSafetyConfirmed":true,"dryRun":true}
                """);
        assertEquals(200, response.statusCode(), response.body());
        assertEquals("SUCCEEDED", mapper.readTree(response.body()).path("permissionProbeStatus").asText(), response.body());
        assertCalls(CONFIG);
    }

    @Test
    @EnabledIfSystemProperty(named = "nq.okx.demo.chrome", matches = "true")
    void chromeExercisesRealLoginAccountsAndLoopbackObservation() throws Exception {
        var frontend = Path.of("../..").toAbsolutePath().normalize().resolve("frontend");
        var evidence = Files.createDirectories(Path.of(System.getProperty("nq.okx.demo.chrome.evidence")));
        var chrome = new ProcessBuilder("node", "node_modules/playwright/cli.js", "test",
                "--config=playwright.config.ts", "okx-demo-balance.spec.ts", "--output=" + evidence.resolve("playwright"))
                .directory(frontend.toFile()).redirectErrorStream(true).redirectOutput(evidence.resolve("chrome.log").toFile());
        chrome.environment().putAll(Map.of(
                "VITE_API_PROXY_TARGET", "http://127.0.0.1:" + port, "E2E_BASE_URL", "http://127.0.0.1:51888",
                "E2E_BROWSER_CHANNEL", "chrome", "NQ_E2E_OKX_DEMO_FIXTURE", "true",
                "NQ_E2E_OKX_DEMO_EVIDENCE", evidence.toString(), "E2E_EXTERNAL_DEV_SERVER", "false"));
        db.admin.update("UPDATE exchange_account_credentials SET permission_scope='TRADE' WHERE credential_id=?", secondaryCredential);
        try {
            runChrome(chrome, evidence);
        } finally {
            db.admin.update("UPDATE exchange_account_credentials SET permission_scope='READ_ONLY' WHERE credential_id=?", secondaryCredential);
        }
        assertCalls(CONFIG, BALANCE, CONFIG, BALANCE);
    }

    private static void runChrome(ProcessBuilder chrome, Path evidence) throws Exception {
        var process = chrome.start();
        try {
            assertTrue(process.waitFor(145, TimeUnit.SECONDS), "Chrome 试验超时");
            assertEquals(0, process.exitValue(), "Chrome 证据：" + evidence.resolve("chrome.log"));
        } finally {
            if (process.isAlive()) {
                process.descendants().forEach(ProcessHandle::destroyForcibly);
                process.destroyForcibly();
            }
        }
    }

    private OkxDemoBalanceObservation read(BooleanSupplier allowed) {
        return as(owner, () -> reader(allowed).observe(owner.userId(), account, credential));
    }

    private OkxDemoBalanceService reader(BooleanSupplier allowed) {
        return runtime(db.jdbc(), mapper, accounts, credentials, kill, allowed).balances();
    }

    private static OkxDemoPrivateReadConfiguration.DemoReadRuntime runtime(JdbcTemplate jdbc, ObjectMapper mapper,
            ExchangeAccountRepository accounts, ExchangeAccountCredentialRepository credentials,
            KillSwitchService kill, BooleanSupplier allowed) {
        var clock = Clock.systemUTC();
        var executor = new JdbcOkxPrivateCredentialExecutor(jdbc, mapper, MASTER_KEY,
                fake.transport(mapper, clock, Duration.ofSeconds(2)));
        return new OkxDemoPrivateReadConfiguration.DemoReadRuntime(new OkxDemoBalanceService(
                accounts, credentials, executor, new ScopedCredentialCapabilityPolicy(Duration.ofHours(1)),
                kill, allowed, clock, IP), OkxRealReadonlyPermissionProbePort.demo(executor, IP, clock, allowed, kill));
    }

    @TestConfiguration(proxyBeanMethods = false)
    static class LocalUpstream {
        @Bean @Primary
        OkxDemoPrivateReadConfiguration.DemoReadRuntime loopback(JdbcTemplate jdbc, ObjectMapper mapper,
                ExchangeAccountRepository accounts, ExchangeAccountCredentialRepository credentials,
                KillSwitchService kill, Environment environment) {
            return runtime(jdbc, mapper, accounts, credentials, kill,
                    () -> OkxDemoPrivateReadConfiguration.permitsOutbound(environment));
        }
    }

    private static TenantIdentity local(long id) {
        return new TenantIdentity(TenantId.LOCAL, "NQ_LOCAL", TenantKind.LOCAL, id);
    }

    private static <T> T as(TenantIdentity identity, Supplier<T> operation) {
        try (var ignored = TenantContext.open(identity)) { return operation.get(); }
    }

    private long createAccount(TenantIdentity identity, String env, String alias) {
        return as(identity, () -> accounts.create(identity.userId(), "OKX", env, alias, null, Instant.now()).exchangeAccountId());
    }

    private long createCredential(long accountId) {
        return as(owner, () -> {
            var now = Instant.now();
            var id = credentials.insertNewVersion(accountId, "OKX_API_V5", PAYLOAD, 1, "PGCRYPTO_PGP_SYM",
                    "synthetic***key", null, now).credentialId();
            assertTrue(credentials.markVerificationResult(id, "VERIFIED", now, null, now));
            assertTrue(credentials.markPermissionProbeInProgress(id, accountId, now));
            assertTrue(credentials.markPermissionProbeResult(id, accountId, "SUCCEEDED", "READ_ONLY", false,
                    true, "PASSED", now, null, false, now));
            return id;
        });
    }

    private void assertCalls(String... paths) {
        assertEquals(List.of(paths).stream().map(path -> new Call("GET", path, "1", true)).toList(), fake.calls());
    }

    private void setKill(String value) {
        db.admin.update("UPDATE kill_switch_states SET status=?, version=version+1, updated_at=now() WHERE scope='GLOBAL_TRADING'",
                value);
    }

    private void setPermission(String value) {
        db.admin.update("UPDATE exchange_account_credentials SET permission_scope=? WHERE credential_id=?", value, credential);
    }

    private Map<String, String> businessState() {
        var state = new LinkedHashMap<String, String>();
        for (String table : TABLES) {
            state.put(table, db.admin.queryForObject("SELECT md5(coalesce(string_agg(to_jsonb(t)::text, ',' "
                    + "ORDER BY to_jsonb(t)::text), '')) FROM " + table + " t", String.class));
        }
        return state;
    }

    private static String endpoint(long account, long credential) {
        return "/api/exchange-accounts/" + account + "/credentials/" + credential + "/demo-balances";
    }

    private HttpResponse<String> get(long account, long credential, String token) throws Exception {
        return request("GET", endpoint(account, credential), token, null);
    }

    private String reason(HttpResponse<String> response) throws Exception {
        return mapper.readTree(response.body()).path("reason").asText();
    }

    private String login(String username) throws Exception {
        var response = request("POST", "/api/auth/login", null,
                mapper.writeValueAsString(Map.of("username", username, "password", "test-password")));
        assertEquals(200, response.statusCode(), "fixture user login");
        return mapper.readTree(response.body()).path("accessToken").asText();
    }

    private HttpResponse<String> request(String method, String path, String token, String body) throws Exception {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).timeout(Duration.ofSeconds(15))
                .method(method, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body));
        if (body != null) request.header("Content-Type", "application/json");
        if (token != null) request.header("Authorization", "Bearer " + token);
        return HttpClient.newHttpClient().send(request.build(), HttpResponse.BodyHandlers.ofString());
    }
}
