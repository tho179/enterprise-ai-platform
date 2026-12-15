package com.tho.enterpriseai.config;

import com.sun.net.httpserver.HttpServer;
import io.micrometer.observation.ObservationRegistry;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.time.Duration;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** A service that stops answering is no longer called; one that answers with errors still is. */
class ServiceClientsTest {

    private final ServiceClients clients = new ServiceClients(ObservationRegistry.NOOP, "shared");
    private final AtomicInteger calls = new AtomicInteger();
    private final AtomicReference<String> token = new AtomicReference<>();
    private volatile int status = 200;
    private HttpServer server;
    private RestClient client;

    @BeforeEach
    void start() throws IOException {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/", exchange -> {
            calls.incrementAndGet();
            token.set(exchange.getRequestHeaders().getFirst("X-Internal-Token"));
            exchange.sendResponseHeaders(status, -1);
            exchange.close();
        });
        server.start();
        client = clients.guarded("other", "http://127.0.0.1:" + server.getAddress().getPort(),
                Duration.ofSeconds(1), Duration.ofSeconds(1));
    }

    @AfterEach
    void stop() {
        server.stop(0);
    }

    private void call() {
        client.get().uri("/x").retrieve().toBodilessEntity();
    }

    @Test
    void theInternalTokenGoesWithEveryCall() {
        call();
        assertEquals("shared", token.get());
    }

    @Test
    void afterFiveFailedConnectionsTheServiceIsNotCalledAgain() {
        server.stop(0);
        for (int attempt = 0; attempt < 5; attempt++) {
            assertThrows(ResourceAccessException.class, this::call);
        }

        ResourceAccessException refused = assertThrows(ResourceAccessException.class, this::call);

        assertTrue(refused.getMessage().contains("not called again yet"), refused.getMessage());
    }

    @Test
    void anErrorStatusIsAnAnswerAndKeepsTheCircuitClosed() {
        status = 503;
        for (int attempt = 0; attempt < 12; attempt++) {
            assertThrows(HttpServerErrorException.class, this::call);
        }
        assertEquals(12, calls.get());
    }
}
