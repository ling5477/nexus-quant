package com.guidinglight.nexusquant.adapter.okx.privateread.transport;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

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
    private final List<OkxPrivateCredentialContext> credentialContexts = new CopyOnWriteArrayList<>();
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
        credentialContexts.clear();
        configuration = new Reply(200, CONFIG_JSON);
        balance = new Reply(200, BALANCE_JSON);
    }

    public OkxPrivateReadTransport transport(ObjectMapper mapper, Clock clock, Duration timeout) {
        var origin = URI.create("http://127.0.0.1:" + server.getAddress().getPort());
        var exchange = JdkOkxPrivateReadTransport.jdkExchange(Duration.ofSeconds(1));
        var transport = new JdkOkxPrivateReadTransport(mapper, clock, timeout, new OkxPrivateHttpExchange() {
            @Override
            public Response get(URI uri, Map<String, String> headers, Duration limit)
                    throws IOException, InterruptedException {
                return exchange.get(loopback(uri), headers, limit);
            }

            @Override
            public Response getWithinDeadline(URI uri, Map<String, String> headers, long deadlineNanos)
                    throws IOException, InterruptedException {
                return exchange.getWithinDeadline(loopback(uri), headers, deadlineNanos);
            }

            private URI loopback(URI uri) {
                assertEquals(JdkOkxPrivateReadTransport.GLOBAL_HOST.resolve(uri.getRawPath()), uri);
                return origin.resolve(uri.getRawPath());
            }
        });
        return (request, credential, environment) -> {
            credentialContexts.add(credential);
            return transport.execute(request, credential, environment);
        };
    }

    public boolean allCredentialBuffersCleared() {
        return !credentialContexts.isEmpty() && credentialContexts.stream().allMatch(context ->
                cleared(context.apiKey()) && cleared(context.secretKey()) && cleared(context.passphrase()));
    }

    private static boolean cleared(char[] value) {
        for (char character : value) {
            if (character != '\0') return false;
        }
        return true;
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
            if (reply.chunkedBody() == null) {
                exchange.sendResponseHeaders(reply.status(), body.length);
                exchange.getResponseBody().write(body);
            } else {
                reply.chunkedBody().write(exchange, reply.status(), body);
            }
        }
    }

    @Override public void close() {
        server.stop(0);
        workers.close();
    }

    public record Reply(int status, String body, Runnable beforeResponse, ChunkedBody chunkedBody) {
        public Reply(int status, String body) { this(status, body, () -> {}); }
        public Reply(int status, String body, Runnable beforeResponse) { this(status, body, beforeResponse, null); }
        public Reply(int status, String body, ChunkedBody chunkedBody) { this(status, body, () -> {}, chunkedBody); }
    }

    /** 有限分块响应用于检查客户端截止时间；根据服务端写入结果记录对端断开。 */
    public static final class ChunkedBody {
        private final Duration pause;
        private final CountDownLatch firstChunk = new CountDownLatch(1);
        private final CompletableFuture<Boolean> disconnected = new CompletableFuture<>();

        public ChunkedBody(Duration pause) {
            this.pause = pause;
        }

        public boolean firstChunkSent() {
            return firstChunk.getCount() == 0;
        }

        public boolean peerDisconnected() throws Exception {
            return disconnected.get(3, TimeUnit.SECONDS);
        }

        private void write(HttpExchange exchange, int status, byte[] body) throws IOException {
            exchange.sendResponseHeaders(status, 0);
            try (var output = exchange.getResponseBody()) {
                for (int offset = 0; offset < body.length; offset += 1024) {
                    if (offset > 0 && !pause.isZero()) Thread.sleep(pause);
                    output.write(body, offset, Math.min(1024, body.length - offset));
                    output.flush();
                    firstChunk.countDown();
                }
            } catch (IOException ex) {
                disconnected.complete(true);
                return;
            } catch (InterruptedException ex) {
                Thread.currentThread().interrupt();
            }
            disconnected.complete(false);
        }
    }

    public record Call(String method, String path, String demoHeader, boolean signedWithFixtureCredential) {}
}
