package com.tho.enterpriseai.gateway;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The real gateway with one service running and one down. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class ServiceDownTest {

    private static final AtomicReference<String> traceParent = new AtomicReference<>();
    private static volatile int answer;
    private static HttpServer workplace;

    @LocalServerPort
    private int port;

    @DynamicPropertySource
    static void services(DynamicPropertyRegistry properties) throws IOException {
        workplace = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        workplace.createContext("/", exchange -> {
            traceParent.set(exchange.getRequestHeaders().getFirst("traceparent"));
            exchange.sendResponseHeaders(answer, -1);
            exchange.close();
        });
        workplace.start();
        properties.add("WORKPLACE_SERVICE_URL", () -> "http://127.0.0.1:" + workplace.getAddress().getPort());
        // Port 9 is the discard port: nothing answers.
        properties.add("WORK_SERVICE_URL", () -> "http://127.0.0.1:9");
    }

    @BeforeEach
    void workplaceAnswers() {
        answer = 204;
    }

    @AfterAll
    static void stop() {
        workplace.stop(0);
    }

    private HttpResponse<String> send(String method, String path) throws Exception {
        return HttpClient.newHttpClient().send(
                HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                        .method(method, HttpRequest.BodyPublishers.noBody()).build(),
                HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    }

    @Test
    void aServiceThatIsDownAnswers503AndTheOthersKeepWorking() throws Exception {
        for (int attempt = 0; attempt < 8; attempt++) {
            HttpResponse<String> response = send(attempt % 2 == 0 ? "GET" : "POST", "/api/work/tasks");
            assertEquals(503, response.statusCode());
            assertTrue(response.body().contains("tạm thời không phản hồi"), response.body());
            assertTrue(response.headers().firstValue("X-Request-Id").isPresent());
        }
        assertEquals(204, send("GET", "/api/holidays").statusCode());
    }

    @Test
    void anErrorOfTheServiceItselfIsPassedOn() throws Exception {
        answer = 500;
        for (int attempt = 0; attempt < 12; attempt++) {
            assertEquals(500, send("GET", "/api/leave-requests").statusCode());
        }
    }

    @Test
    void theTraceGoesOnToTheService() throws Exception {
        send("GET", "/api/holidays");
        assertNotNull(traceParent.get());
    }
}
