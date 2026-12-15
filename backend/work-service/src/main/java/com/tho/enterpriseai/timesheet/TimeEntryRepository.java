package com.tho.enterpriseai.timesheet;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

public interface TimeEntryRepository extends JpaRepository<TimeEntry, UUID>, JpaSpecificationExecutor<TimeEntry> {

    List<TimeEntry> findByUserIdAndWorkDateBetweenOrderByWorkDateAscCreatedAtAsc(UUID userId, LocalDate from, LocalDate to);

    /** Hours of that day, rejected ones aside. */
    @Query("""
            select coalesce(sum(e.hours), 0) from TimeEntry e
            where e.user.id = :userId and e.workDate = :day and e.status <> 'REJECTED'""")
    double hoursOn(@Param("userId") UUID userId, @Param("day") LocalDate day);
}
