package com.tho.enterpriseai.chat;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.UUID;

/** One question and the assistant's answer (migration V8). */
@Entity
@Table(name = "chat_messages")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatMessageEntity {

    public static final String ANSWERED = "ANSWERED";
    public static final String REFUSED = "REFUSED";

    @Id
    private UUID id;

    @Column(name = "session_id", nullable = false)
    private UUID sessionId;

    @Column(nullable = false, length = 2000)
    private String question;

    @Column(nullable = false, columnDefinition = "text")
    private String answer;

    /** ANSWERED (with citations) or REFUSED (no evidence). */
    @Column(nullable = false, length = 16)
    private String status;

    @Column(name = "model_used", length = 128)
    private String modelUsed;

    private Boolean verified;

    @Column(name = "latency_ms", nullable = false)
    private long latencyMs;

    @Column(name = "guardrail_flags", length = 500)
    private String guardrailFlags;

    /** 1 helpful, -1 wrong, null not rated. */
    private Short feedback;

    @Column(name = "feedback_note", length = 1000)
    private String feedbackNote;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;
}
