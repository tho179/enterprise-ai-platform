package com.tho.enterpriseai.task;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.UUID;

public interface WorkTaskRepository extends JpaRepository<WorkTask, UUID>, JpaSpecificationExecutor<WorkTask> {

    record TaskHours(UUID taskId, double hours) {
    }

    record Counts(long myOpen, long myOverdue, long toAccept) {
    }

    /** Hours logged on these tasks, without the ones the manager rejected. */
    @Query("""
            select new com.tho.enterpriseai.task.WorkTaskRepository$TaskHours(e.task.id, sum(e.hours))
            from TimeEntry e where e.task.id in :taskIds and e.status <> 'REJECTED' group by e.task.id""")
    List<TaskHours> loggedHours(@Param("taskIds") Collection<UUID> taskIds);

    List<WorkTask> findByAssigneeIdAndStatusInOrderByDueDateAsc(UUID assigneeId, Collection<String> statuses);

    /** For the menu badges: own open and overdue tasks, and results waiting for this person to accept. */
    @Query("""
            select new com.tho.enterpriseai.task.WorkTaskRepository$Counts(
                count(case when t.assignee.id = :viewerId and t.status in ('TODO', 'IN_PROGRESS') then 1 end),
                count(case when t.assignee.id = :viewerId and t.status in ('TODO', 'IN_PROGRESS')
                            and t.dueDate < :today then 1 end),
                count(case when t.status = 'SUBMITTED' and t.assignee.id <> :viewerId
                            and (t.assignee.managerId = :viewerId or t.assignee.departmentHeadId = :viewerId
                                 or :everyone = true) then 1 end))
            from WorkTask t""")
    Counts counts(@Param("viewerId") UUID viewerId, @Param("everyone") boolean everyone, @Param("today") LocalDate today);
}
