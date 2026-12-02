package com.tho.enterpriseai.notification;

import java.time.LocalDateTime;
import java.util.UUID;

public record NotificationDto(UUID id, String title, String body, String href, boolean read, LocalDateTime createdAt) {

    static NotificationDto from(NotificationEntity entity) {
        return new NotificationDto(entity.getId(), entity.getTitle(), entity.getBody(), entity.getHref(),
                entity.isRead(), entity.getCreatedAt());
    }
}
