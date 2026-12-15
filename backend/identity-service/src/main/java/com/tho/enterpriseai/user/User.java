package com.tho.enterpriseai.user;

import com.tho.enterpriseai.department.Department;
import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "users")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class User {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false)
    private String fullName;

    @Column(nullable = false, unique = true)
    private String email;

    @Column(nullable = false)
    private String password;

    @Column(nullable = false)
    private String role;

    @Column
    private Boolean active;

    @Column(nullable = false)
    private LocalDateTime createdAt;

    /** Direct manager, who approves this person's leave requests; null = any manager. */
    @Column(name = "manager_id")
    private UUID managerId;

    /** Job title, kept by the administrator (HR data). */
    @Column
    private String position;

    /** Department, kept by the administrator (HR data). */
    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "department_id")
    private Department department;

    /** The only profile field the user edits. */
    @Column
    private String phone;

    /** Set when an administrator chose the password: the user must replace it first. */
    @Column(nullable = false)
    private boolean mustChangePassword;

    /** Tokens issued before this moment are refused (sessions end on a password change). */
    @Column
    private LocalDateTime passwordChangedAt;

    @Column
    private LocalDateTime updatedAt;

    public boolean isActive() {
        return active == null || active;
    }

    public String departmentName() {
        return department == null ? null : department.getName();
    }

}
