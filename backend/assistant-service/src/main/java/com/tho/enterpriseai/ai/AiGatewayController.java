package com.tho.enterpriseai.ai;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/** The only route from the browser to the AI service. */
@RestController
@RequestMapping("/api/ai")
public class AiGatewayController {

    private final AiGatewayService gateway;
    private final com.tho.enterpriseai.chat.ChatHistoryService history;
    private final AiMonitoringService monitoring;

    public AiGatewayController(
            AiGatewayService gateway,
            com.tho.enterpriseai.chat.ChatHistoryService history,
            AiMonitoringService monitoring
    ) {
        this.gateway = gateway;
        this.history = history;
        this.monitoring = monitoring;
    }

    @PostMapping("/chat")
    public Map<String, Object> chat(@RequestBody Map<String, Object> request) {
        // Stored with its citations; the context is rebuilt from the stored history (ADR 0005).
        return history.ask(request);
    }

    @PostMapping("/search")
    public Map<String, Object> search(@RequestBody Map<String, Object> request) {
        return gateway.search(request);
    }

    @GetMapping("/scopes")
    public List<Map<String, Object>> scopes() {
        return gateway.scopes();
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return gateway.status();
    }

    @GetMapping("/monitoring")
    public Map<String, Object> monitoring(@RequestParam(defaultValue = "7") int days) {
        return monitoring.summary(days);
    }

    @GetMapping("/audit")
    public List<AiAuditLogEntity> audit(@RequestParam(defaultValue = "50") int limit) {
        return gateway.recentAudit(limit);
    }
}
