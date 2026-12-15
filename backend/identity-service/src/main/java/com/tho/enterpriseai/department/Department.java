package com.tho.enterpriseai.department;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;
import java.util.UUID;

/** A department of the company (V4): who belongs to it is on the account, who leads it is here. */
@Entity
@Table(name = "departments")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Department {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    /** Short code used in the employee import, e.g. "CNTT". */
    @Column(nullable = false, unique = true, length = 20)
    private String code;

    @Column(nullable = false, unique = true, length = 120)
    private String name;

    /** Field of work, e.g. "Công nghệ thông tin". */
    @Column(length = 120)
    private String field;

    /** The head, a MANAGER: sees the work and evaluations of the whole department. */
    @Column(name = "head_id")
    private UUID headId;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;
}
