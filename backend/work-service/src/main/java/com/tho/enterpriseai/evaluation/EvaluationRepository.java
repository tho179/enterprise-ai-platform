package com.tho.enterpriseai.evaluation;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.UUID;

public interface EvaluationRepository extends JpaRepository<Evaluation, UUID>, JpaSpecificationExecutor<Evaluation> {

    record StatusCount(String status, long total, Double averageScore) {
    }

    @Query("select e from Evaluation e where e.employee.id = :employeeId order by e.period.endDate desc")
    List<Evaluation> ofEmployee(@Param("employeeId") UUID employeeId);

    /** How far a period is, for the people this viewer leads. */
    @Query("""
            select new com.tho.enterpriseai.evaluation.EvaluationRepository$StatusCount(e.status, count(e), avg(e.finalScore))
            from Evaluation e
            where e.period.id = :periodId and e.employee.id <> :viewerId
              and (:everyone = true or e.employee.managerId = :viewerId or e.employee.departmentHeadId = :viewerId)
            group by e.status""")
    List<StatusCount> progress(@Param("periodId") UUID periodId, @Param("viewerId") UUID viewerId,
                               @Param("everyone") boolean everyone);
}
