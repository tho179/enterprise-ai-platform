package com.tho.enterpriseai.leave;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.UUID;

public interface LeaveRequestRepository extends JpaRepository<LeaveRequestEntity, UUID>,
        JpaSpecificationExecutor<LeaveRequestEntity> {

    record StatusCount(String status, long requests, double days) {
    }

    List<LeaveRequestEntity> findByStatusAndEndDateGreaterThanEqual(String status, LocalDate day);

    /** Per status, the requests this person decides on: their direct reports', or everyone's for an administrator. */
    @Query("""
            select new com.tho.enterpriseai.leave.LeaveRequestRepository$StatusCount(l.status, count(l), sum(l.totalDays))
            from LeaveRequestEntity l
            where l.user.id <> :deciderId and (:everyone = true or l.user.managerId = :deciderId)
            group by l.status""")
    List<StatusCount> countDecidedBy(@Param("deciderId") UUID deciderId, @Param("everyone") boolean everyone);

    /** Requests of this user, in these states, that share at least one day with [from, to]. */
    @Query("""
            select count(l) > 0 from LeaveRequestEntity l
            where l.user.id = :userId and l.status in :statuses
              and l.startDate <= :to and l.endDate >= :from""")
    boolean overlaps(@Param("userId") UUID userId, @Param("statuses") Collection<String> statuses,
                     @Param("from") LocalDate from, @Param("to") LocalDate to);

    /** Paid days (total minus unpaid) of this user's requests in these states that start within [from, to]. */
    @Query("""
            select coalesce(sum(l.totalDays - l.unpaidDays), 0) from LeaveRequestEntity l
            where l.user.id = :userId and l.status in :statuses
              and l.startDate between :from and :to""")
    double sumDays(@Param("userId") UUID userId, @Param("statuses") Collection<String> statuses,
                   @Param("from") LocalDate from, @Param("to") LocalDate to);
}
