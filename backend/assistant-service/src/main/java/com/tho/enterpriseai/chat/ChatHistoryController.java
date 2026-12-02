package com.tho.enterpriseai.chat;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/** A user's own chat history (ADR 0005). Questions are asked through /api/ai/chat. */
@RestController
@RequestMapping("/api/chat")
public class ChatHistoryController {

    private final ChatHistoryService history;

    public ChatHistoryController(ChatHistoryService history) {
        this.history = history;
    }

    public record FeedbackRequest(int value, String note) {
    }

    @GetMapping("/sessions")
    public List<Map<String, Object>> sessions() {
        return history.mySessions();
    }

    @GetMapping("/sessions/{id}")
    public Map<String, Object> session(@PathVariable UUID id) {
        return history.session(id);
    }

    @DeleteMapping("/sessions/{id}")
    public ResponseEntity<Void> delete(@PathVariable UUID id) {
        history.delete(id);
        return ResponseEntity.noContent().build();
    }

    @DeleteMapping("/sessions")
    public Map<String, Integer> deleteAll() {
        return Map.of("deleted", history.deleteAll());
    }

    @PostMapping("/messages/{id}/feedback")
    public ResponseEntity<Void> feedback(@PathVariable UUID id, @RequestBody FeedbackRequest request) {
        history.feedback(id, request.value(), request.note());
        return ResponseEntity.noContent().build();
    }
}
