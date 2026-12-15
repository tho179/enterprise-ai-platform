package com.tho.enterpriseai.ticket;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

public interface TicketRepository extends JpaRepository<TicketEntity, UUID>, JpaSpecificationExecutor<TicketEntity> {

    record QueueCounts(long toAssign, long inProgress, long done, long urgent, long mine) {
    }

    /** The whole queue at a glance; {@code mine} are the tickets this person is working on. */
    @Query("""
            select new com.tho.enterpriseai.ticket.TicketRepository$QueueCounts(
                count(case when t.status in ('OPEN', 'REOPENED') then 1 end),
                count(case when t.status = 'IN_PROGRESS' then 1 end),
                count(case when t.status in ('RESOLVED', 'CLOSED') then 1 end),
                count(case when t.priority = 'URGENT' and t.status not in ('RESOLVED', 'CLOSED') then 1 end),
                count(case when t.status = 'IN_PROGRESS' and a.id = :handlerId then 1 end))
            from TicketEntity t left join t.assignee a""")
    QueueCounts queueCounts(@Param("handlerId") UUID handlerId);

    @Query("select t from TicketEntity t where t.assignee is not null and (t.createdAt >= :since or t.resolvedAt is null)")
    List<TicketEntity> takenSince(@Param("since") LocalDateTime since);

    /** Next number for IT-<year>-<number>; a sequence never hands the same number out twice. */
    @Query(value = "select nextval('it_ticket_number_seq')", nativeQuery = true)
    long nextNumber();
}
