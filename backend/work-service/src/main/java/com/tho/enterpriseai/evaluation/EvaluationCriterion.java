package com.tho.enterpriseai.evaluation;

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

import java.util.UUID;

/** What a department is evaluated on and how much it weighs; the weights of one set add up to 100. */
@Entity
@Table(name = "evaluation_criteria")
@Getter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class EvaluationCriterion {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    /** null = the company's default set. */
    @Column(name = "department_id")
    private UUID departmentId;

    @Column(nullable = false, length = 200)
    private String name;

    @Column(length = 500)
    private String description;

    @Column(nullable = false)
    private int weight;

    @Column(name = "sort_order", nullable = false)
    private int sortOrder;
}
