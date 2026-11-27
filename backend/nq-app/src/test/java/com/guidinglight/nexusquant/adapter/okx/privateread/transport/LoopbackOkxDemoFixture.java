package com.guidinglight.nexusquant.adapter.okx.privateread.transport;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;

import static org.junit.jupiter.api.Assertions.assertEquals;

/** 只在测试 HTTP 边界把已固定的 OKX URI 转发至本机，保留方法和签名头的可断言事实。 */
public final class LoopbackOkxDemoFixture implements AutoCloseable {
    public static final String KEY = "synthetic-okx-key-marker";
    public static final String SECRET = "synthetic-okx-secret-marker";
    public static final String PASSPHRASE = "synthetic-okx-passphrase-marker";
    public static final String IP = "203.0.113.8";
    public static final String EXACT_TOTAL = "123456789012345678.123456789012345678";
    public static final String CONFIG = "/api/v5/account/config";
    public static final String BALANCE = "/api/v5/account/balance";
    public static final String CONFIG_JSON = "{\"code\":\"0\",\"data\":[{\"perm\":\"read\",\"ip\":\"" + IP + "\"}]}";
    public static final String BALANCE_JSON = """
            {"code":"0","data":[{"details":[
            {"ccy":"USDT","cashBal":"%s","availBal":"123456789012345678.123456789012345677",
             "frozenBal":"0.000000000000000001","uTime":"1750000000000"},
            {"ccy":"BTC","cashBal":"0","availBal":"0.0000","frozenBal":"0","uTime":"1750000000000"}
            ]}],"privateIgnoredValue":"%s"}
            """.formatted(EXACT_TOTAL, SECRET);

    private final HttpServer server;
    private final java.util.concurrent.ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor();
    private final List<Call> calls = new CopyOnWriteArrayList<>();
    public volatile Reply configuration = new Reply(200, CONFIG_JSON, () -> {});
    public volatile Reply balance = new Reply(200, BALANCE_JSON, () -> {});

    public LoopbackOkxDemoFixture() throws IOException {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.setExecutor(workers);
        server.createContext("/", this::respond);
        server.start();
    }

    public List<Call> calls() { return List.copyOf(calls); }

    public void clear() {
        calls.clear();
        configuration = new Reply(200, CONFIG_JSON);
        balance = new Reply(200, BALANCE_JSON);
    }

    public OkxPrivateReadTransport transport(ObjectMapper mapper, Clock clock, Duration timeout) {
        var origin = URI.create("http://127.0.0.1:" + server.getAddress().getPort());
        var client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1))
                .followRedirects(HttpClient.Redirect.NEVER).build();
        var transport = new JdkOkxPrivateReadTransport(mapper, clock, timeout, (uri, headers, limit) -> {
            assertEquals(JdkOkxPrivateReadTransport.GLOBAL_HOST.resolve(uri.getRawPath()), uri);
            var request = HttpRequest.newBuilder(origin.resolve(uri.getRawPath())).timeout(limit).GET();
            headers.forEach(request::header);
            var response = client.send(request.build(), HttpResponse.BodyHandlers.ofByteArray());
            return new OkxPrivateHttpExchange.Response(response.statusCode(), response.body());
        });
        return transport::execute;
    }

    private void respond(HttpExchange exchange) throws IOException {
        try (exchange) {
            var headers = exchange.getRequestHeaders();
            String path = exchange.getRequestURI().getRawPath();
            calls.add(new Call(exchange.getRequestMethod(), path, headers.getFirst("x-simulated-trading"),
                    KEY.equals(headers.getFirst("OK-ACCESS-KEY"))
                    && PASSPHRASE.equals(headers.getFirst("OK-ACCESS-PASSPHRASE"))
                    && headers.getFirst("OK-ACCESS-SIGN") != null));
            Reply reply = switch (path) {
                case CONFIG -> configuration;
                case BALANCE -> balance;
                default -> new Reply(404, "{}");
            };
            reply.beforeResponse().run();
            byte[] body = reply.body().getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(reply.status(), body.length);
            exchange.getResponseBody().write(body);
        }
    }

    @Override public void close() {
        server.stop(0);
        workers.close();
    }

    public record Reply(int status, String body, Runnable beforeResponse) {
        public Reply(int status, String body) { this(status, body, () -> {}); }
    }

    public record Call(String method, String path, String demoHeader, boolean signedWithFixtureCredential) {}
}
