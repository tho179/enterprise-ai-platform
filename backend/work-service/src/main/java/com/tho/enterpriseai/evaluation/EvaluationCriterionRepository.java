package com.tho.enterpriseai.evaluation;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface EvaluationCriterionRepository extends JpaRepository<EvaluationCriterion, UUID> {

    /** departmentId null finds the company's default. */
    List<EvaluationCriterion> findByDepartmentIdOrderBySortOrder(UUID departmentId);
}
