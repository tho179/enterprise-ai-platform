package com.tho.enterpriseai.chat;

import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Reviewers' queue of 👍-rated answers (ADR 0008); MANAGER and ADMIN only (SecurityConfig). */
@RestController
@RequestMapping("/api/knowledge/suggestions")
public class QaSuggestionController {

    private final QaSuggestionService suggestions;

    public QaSuggestionController(QaSuggestionService suggestions) {
        this.suggestions = suggestions;
    }

    public record ReviewRequest(String note) {
    }

    @GetMapping
    public List<Map<String, Object>> list(@RequestParam(required = false) String status) {
        return suggestions.list(status);
    }

    @PostMapping("/{id}/accept")
    public Map<String, Object> accept(@PathVariable UUID id, @RequestBody(required = false) ReviewRequest request) {
        return suggestions.review(id, true, request == null ? null : request.note());
    }

    @PostMapping("/{id}/reject")
    public Map<String, Object> reject(@PathVariable UUID id, @RequestBody(required = false) ReviewRequest request) {
        return suggestions.review(id, false, request == null ? null : request.note());
    }

    @GetMapping("/export")
    public List<Map<String, Object>> export() {
        return suggestions.exportAccepted();
    }
}
