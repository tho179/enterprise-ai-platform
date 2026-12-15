package com.tho.enterpriseai.document;

import com.sun.net.httpserver.HttpServer;
import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.document.dto.FieldSuggestionsDto;
import io.micrometer.observation.ObservationRegistry;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** What goes to the AI service, and that the form is never held up when it fails. */
class AiFieldClientTest {

    private final AtomicReference<String> sent = new AtomicReference<>();
    private final MockMultipartFile file =
            new MockMultipartFile("file", "Bảng lương Nguyễn A.pdf", "application/pdf", "%PDF-1.4".getBytes());
    private volatile int status = 200;
    private volatile String answer = "{}";
    private HttpServer server;
    private AiFieldClient client;

    @BeforeEach
    void start() throws IOException {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/suggest-fields", exchange -> {
            sent.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            byte[] body = answer.getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(status, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
        client = new AiFieldClient(new ServiceClients(ObservationRegistry.NOOP, "shared"),
                "http://127.0.0.1:" + server.getAddress().getPort(), 2000);
    }

    @AfterEach
    void stop() {
        server.stop(0);
    }

    @Test
    void theProposalsAndTheirQuotesComeBack() {
        answer = """
                {"available": true, "reason": null, "model": "m",
                 "fields": {"title": {"value": "Quy chế tài chính", "quote": "QUY CHẾ TÀI CHÍNH"}}}""";

        FieldSuggestionsDto result = client.suggest(file, "pdf", "noi_bo");

        assertTrue(result.available());
        assertEquals(new FieldSuggestionsDto.Suggestion("Quy chế tài chính", "QUY CHẾ TÀI CHÍNH"),
                result.fields().get("title"));
        assertTrue(sent.get().contains("noi_bo") && sent.get().contains("%PDF-1.4"), sent.get());
    }

    @Test
    void thePersonsFileNameStaysHere() {
        client.suggest(file, "pdf", "noi_bo");

        assertTrue(sent.get().contains("filename=\"upload.pdf\""), sent.get());
        assertFalse(sent.get().contains("Nguy"), sent.get());
    }

    @Test
    void aFailureIsAnEmptyProposal() {
        status = 500;
        assertEquals(FieldSuggestionsDto.none("failed"), client.suggest(file, "pdf", "noi_bo"));
        status = 200;
        assertEquals(FieldSuggestionsDto.none("failed"), client.suggest(file, "pdf", "noi_bo"));  // "{}"
        server.stop(0);
        assertEquals(FieldSuggestionsDto.none("failed"), client.suggest(file, "pdf", "noi_bo"));
    }
}
