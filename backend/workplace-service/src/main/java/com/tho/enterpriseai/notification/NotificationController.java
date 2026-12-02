package com.tho.enterpriseai.notification;

import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/notifications")
public class NotificationController {

    private final NotificationService service;

    public NotificationController(NotificationService service) {
        this.service = service;
    }

    @GetMapping
    public List<NotificationDto> list() {
        return service.mine();
    }

    @PatchMapping("/{id}/read")
    public Map<String, Boolean> markRead(@PathVariable UUID id) {
        service.markRead(id);
        return Map.of("success", true);
    }

    @PatchMapping("/read-all")
    public Map<String, Boolean> markAllRead() {
        service.markAllRead();
        return Map.of("success", true);
    }
}
