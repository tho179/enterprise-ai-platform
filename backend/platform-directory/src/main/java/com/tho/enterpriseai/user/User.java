package com.tho.enterpriseai.user;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;
import java.util.UUID;

/**
 * A service's own copy of an account. identity-service owns accounts; this
 * copy follows its {@code user.upserted} events (UserDirectorySync) and serves
 * the rules of the service that holds it: who manages whom, whose name is on a
 * request, who is told. It holds no password and only the sync writes it.
 */
@Entity
@Table(name = "user_directory")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class User {

    @Id
    private UUID id;

    @Column(nullable = false)
    private String fullName;

    @Column(nullable = false, unique = true)
    private String email;

    @Column(nullable = false)
    private String role;

    @Column
    private Boolean active;

    @Column(nullable = false)
    private LocalDateTime createdAt;

    /** Direct manager, who approves this person's leave requests; null = any manager. */
    @Column(name = "manager_id")
    private UUID managerId;

    @Column
    private String position;

    @Column
    private String department;

    @Column(name = "department_id")
    private UUID departmentId;

    /** Head of that department: sees its reports, but does not approve leave for others' teams. */
    @Column(name = "department_head_id")
    private UUID departmentHeadId;

    @Column
    private String phone;

    @Column(nullable = false)
    private boolean mustChangePassword;

    @Column
    private LocalDateTime passwordChangedAt;

    @Column
    private LocalDateTime updatedAt;

    public boolean isActive() {
        return active == null || active;
    }
}
