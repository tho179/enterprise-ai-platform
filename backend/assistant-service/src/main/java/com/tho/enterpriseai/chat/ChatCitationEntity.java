package com.tho.enterpriseai.chat;

import jakarta.persistence.*;
import lombok.*;

import java.util.UUID;

/** A passage an answer cited, with its text as it was then (migration V8). */
@Entity
@Table(name = "chat_citations")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatCitationEntity {

    @Id
    private UUID id;

    @Column(name = "message_id", nullable = false)
    private UUID messageId;

    @Column(name = "citation_index", nullable = false)
    private int citationIndex;

    @Column(name = "chunk_id", nullable = false)
    private String chunkId;

    @Column(name = "document_id", length = 64)
    private String documentId;

    @Column(name = "document_version_id", length = 64)
    private String documentVersionId;

    private String title;

    @Column(length = 64)
    private String pages;

    @Column(name = "section_path", length = 1000)
    private String sectionPath;

    @Column(nullable = false, columnDefinition = "text")
    private String snippet;

    @Column(name = "source_type", length = 16)
    private String sourceType;

    @Column(name = "source_uri", length = 1024)
    private String sourceUri;

    @Column(length = 32)
    private String authority;

    /** Relevance of the passage when the answer was given; null for citations saved before V3. */
    private Double score;
}
