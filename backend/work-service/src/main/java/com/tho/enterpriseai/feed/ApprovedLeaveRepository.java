package com.tho.enterpriseai.feed;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

public interface ApprovedLeaveRepository extends JpaRepository<ApprovedLeave, UUID> {

    List<ApprovedLeave> findByEndDateGreaterThanEqual(LocalDate day);

    /** Leave of this person that shares at least one day with [from, to]. */
    @Query("select l from ApprovedLeave l where l.userId = :userId and l.startDate <= :to and l.endDate >= :from")
    List<ApprovedLeave> ofPerson(@Param("userId") UUID userId, @Param("from") LocalDate from, @Param("to") LocalDate to);
}
