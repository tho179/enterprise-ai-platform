package com.tho.enterpriseai.messaging;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/**
 * The events the services exchange through RabbitMQ (ADR 0015). Each is published
 * to the topic exchange {@link #EXCHANGE} with its type as the routing key, inside
 * an {@link EventEnvelope}. Payloads only grow: a consumer ignores fields it does
 * not know, so a field is never renamed or removed.
 */
public final class Events {

    public static final String EXCHANGE = "enterprise.events";
    /** Messages a consumer gave up on (after its retries) land here, one queue per consumer. */
    public static final String DEAD_LETTER_EXCHANGE = "enterprise.events.dlx";

    public static final String USER_UPSERTED = "user.upserted";
    public static final String DOCUMENT_INDEX_CHANGED = "document.index-changed";
    public static final String NOTIFICATION_REQUESTED = "notification.requested";
    public static final String USER_EMAIL_CHANGED = "user.email-changed";

    private Events() {
    }

    /** identity-service: an account was created or changed; the full current state. */
    public record UserUpserted(
            UUID id,
            String fullName,
            String email,
            String role,
            boolean active,
            UUID managerId,
            String position,
            String department,
            String phone,
            boolean mustChangePassword,
            LocalDateTime passwordChangedAt,
            LocalDateTime createdAt,
            LocalDateTime updatedAt
    ) {
    }

    /** document-service: what the AI stores hold changed, so cached answers may be stale. */
    public record DocumentIndexChanged(UUID documentId, String reason) {
    }

    /**
     * Any service: tell people something. {@code userId} names one person;
     * otherwise every active account with one of {@code roles} is told.
     */
    public record NotificationRequested(UUID userId, List<String> roles, String title, String body, String href) {
    }

    /**
     * identity-service: an administrator changed someone's sign-in e-mail. Services
     * that key their own rows by e-mail (chat history, document owners) move them to
     * the new address; audit logs keep the address used at the time.
     */
    public record UserEmailChanged(UUID userId, String oldEmail, String newEmail) {
    }
}
