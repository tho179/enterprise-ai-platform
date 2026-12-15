package com.tho.enterpriseai.feed;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.UUID;

/** Copy of an IT ticket someone took: the work of the IT staff, counted without entering it twice. */
@Entity
@Table(name = "handled_tickets")
@Getter
@NoArgsConstructor
@AllArgsConstructor
public class HandledTicket {

    @Id
    private UUID id;

    @Column(name = "ticket_code", nullable = false, length = 32)
    private String ticketCode;

    @Column(nullable = false, length = 300)
    private String title;

    @Column(nullable = false, length = 16)
    private String priority;

    @Column(nullable = false, length = 16)
    private String status;

    @Column(name = "assignee_id", nullable = false)
    private UUID assigneeId;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "assigned_at")
    private LocalDateTime assignedAt;

    @Column(name = "resolved_at")
    private LocalDateTime resolvedAt;

    @Column(name = "reopen_count", nullable = false)
    private int reopenCount;
}
