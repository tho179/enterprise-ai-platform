package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.user.User;
import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "it_tickets")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class TicketEntity {

    public static final String OPEN = "OPEN";
    public static final String IN_PROGRESS = "IN_PROGRESS";
    public static final String RESOLVED = "RESOLVED";
    public static final String CLOSED = "CLOSED";
    public static final String REOPENED = "REOPENED";

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    /** Optimistic lock: two IT staff cannot both take or resolve one ticket (V6). */
    @Version
    private Long version;

    @Column(name = "ticket_code", nullable = false, unique = true, length = 32)
    private String ticketCode;

    @ManyToOne(fetch = FetchType.EAGER, optional = false)
    @JoinColumn(name = "requester_id", nullable = false)
    private User requester;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "assignee_id")
    private User assignee;

    @Column(nullable = false, length = 300)
    private String title;

    @Column(nullable = false, length = 5000)
    private String description;

    @Column(name = "attachment_name")
    private String attachmentName;

    @Column(name = "attachment_path", length = 1024)
    private String attachmentPath;

    @Column(name = "attachment_size")
    private Long attachmentSize;

    @Column(name = "attachment_type", length = 128)
    private String attachmentType;

    @Column(nullable = false, length = 16)
    private String category;

    @Column(nullable = false, length = 16)
    private String priority;

    @Column(name = "ai_category", length = 16)
    private String aiCategory;

    @Column(name = "ai_priority", length = 16)
    private String aiPriority;

    @Column(name = "ai_confidence")
    private Double aiConfidence;

    @Column(nullable = false, length = 16)
    private String status;

    @Column(name = "resolution_note", length = 5000)
    private String resolutionNote;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "assigned_at")
    private LocalDateTime assignedAt;

    @Column(name = "resolved_at")
    private LocalDateTime resolvedAt;

    @Column(name = "closed_at")
    private LocalDateTime closedAt;

    /** How often the requester said the problem was still there. */
    @Column(name = "reopen_count", nullable = false)
    private int reopenCount;
}
