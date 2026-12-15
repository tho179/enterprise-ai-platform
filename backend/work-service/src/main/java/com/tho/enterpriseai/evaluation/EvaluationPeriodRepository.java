package com.tho.enterpriseai.evaluation;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface EvaluationPeriodRepository extends JpaRepository<EvaluationPeriod, UUID> {

    boolean existsByNameIgnoreCase(String name);
}
