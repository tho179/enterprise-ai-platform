package com.tho.enterpriseai.chat;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.UUID;

/** A 👍-rated answer offered to reviewers as a regression question (migration V9, ADR 0008). */
@Entity
@Table(name = "qa_suggestions")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QaSuggestionEntity {

    public static final String PENDING = "PENDING";
    public static final String ACCEPTED = "ACCEPTED";
    public static final String REJECTED = "REJECTED";

    @Id
    private UUID id;

    @Column(name = "message_id", nullable = false, unique = true)
    private UUID messageId;

    @Column(nullable = false, length = 2000)
    private String question;

    @Column(nullable = false, columnDefinition = "text")
    private String answer;

    /** Cited chunk ids, comma separated: the gold passages of the regression question. */
    @Column(name = "chunk_ids", nullable = false, length = 2000)
    private String chunkIds;

    @Column(name = "document_titles", length = 2000)
    private String documentTitles;

    @Column(nullable = false, length = 16)
    private String status;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "reviewed_by")
    private String reviewedBy;

    @Column(name = "reviewed_at")
    private LocalDateTime reviewedAt;

    @Column(name = "review_note", length = 1000)
    private String reviewNote;
}
