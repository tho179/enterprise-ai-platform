package com.tho.enterpriseai.user;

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

    public boolean isActive() {
        return active == null || active;
    }

}
