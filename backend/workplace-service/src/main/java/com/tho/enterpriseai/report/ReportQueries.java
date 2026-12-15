package com.tho.enterpriseai.report;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * The report figures, added up by PostgreSQL: a company with thousands of people
 * costs a few grouped queries, not all its rows in memory.
 */
@Repository
class ReportQueries {

    /** Whose figures: everyone (administrators), or the people the viewer manages directly or as department head. */
    record Scope(UUID viewerId, boolean everyone, UUID departmentId, int year) {

        String people() {
            return "u.id <> :viewer"
                    + (everyone ? "" : " AND (u.manager_id = :viewer OR u.department_head_id = :viewer)")
                    + department();
        }

        String department() {
            return departmentId == null ? "" : " AND u.department_id = :department";
        }

        Map<String, Object> params() {
            Map<String, Object> params = new HashMap<>();
            params.put("viewer", viewerId);
            params.put("from", LocalDate.of(year, 1, 1));
            params.put("to", LocalDate.of(year + 1, 1, 1));
            if (departmentId != null) {
                params.put("department", departmentId);
            }
            return params;
        }
    }

    record StatusRow(String status, long requests, double days, double unpaidDays) {
    }

    record GroupCount(String name, long total) {
    }

    record TicketFigures(Double averageResolutionHours, long openUrgent, long aiProposals, long aiAgreeing,
                         long reclassified) {
    }

    private final JdbcClient jdbc;

    ReportQueries(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    List<StatusRow> leaveByStatus(Scope scope) {
        return jdbc.sql("""
                        SELECT l.status, count(*) AS requests, sum(l.total_days) AS days, sum(l.unpaid_days) AS unpaid_days
                        FROM leave_requests l JOIN user_directory u ON u.id = l.user_id
                        WHERE l.start_date >= :from AND l.start_date < :to AND %s
                        GROUP BY l.status""".formatted(scope.people()))
                .params(scope.params()).query(StatusRow.class).list();
    }

    /** Hours from sending to the decision, for the requests someone decided; null when there is none. */
    Double averageDecisionHours(Scope scope) {
        return jdbc.sql("""
                        SELECT round(avg(extract(epoch FROM l.decided_at - l.created_at)) / 3600, 1)::float8
                        FROM leave_requests l JOIN user_directory u ON u.id = l.user_id
                        WHERE l.start_date >= :from AND l.start_date < :to
                          AND l.approver_id IS NOT NULL AND l.decided_at IS NOT NULL AND %s""".formatted(scope.people()))
                .params(scope.params()).query((row, number) -> (Double) row.getObject(1)).list().get(0);
    }

    /** Active people with their leave of the year, the most days first. */
    List<ReportService.EmployeeLeave> employees(Scope scope, String q, double daysPerYear, int page, int size) {
        return jdbc.sql("""
                        SELECT u.id AS user_id, u.full_name, u.department,
                               coalesce(sum(l.total_days) FILTER (WHERE l.status = 'APPROVED'), 0) AS approved_days,
                               coalesce(sum(l.unpaid_days) FILTER (WHERE l.status = 'APPROVED'), 0) AS unpaid_days,
                               coalesce(sum(l.total_days) FILTER (WHERE l.status = 'PENDING'), 0) AS pending_days,
                               greatest(0, :allowance - coalesce(sum(l.total_days - l.unpaid_days)
                                   FILTER (WHERE l.status = 'APPROVED'), 0)) AS remaining_days,
                               count(l.id) AS requests
                        FROM user_directory u
                        LEFT JOIN leave_requests l ON l.user_id = u.id AND l.start_date >= :from AND l.start_date < :to
                        WHERE u.active AND lower(u.full_name) LIKE :q AND %s
                        GROUP BY u.id, u.full_name, u.department
                        ORDER BY approved_days DESC, u.full_name, u.id
                        LIMIT :size OFFSET :offset""".formatted(scope.people()))
                .params(scope.params()).param("q", like(q)).param("allowance", daysPerYear)
                .param("size", size).param("offset", (long) page * size)
                .query(ReportService.EmployeeLeave.class).list();
    }

    long countEmployees(Scope scope, String q) {
        return jdbc.sql("SELECT count(*) FROM user_directory u WHERE u.active AND lower(u.full_name) LIKE :q AND "
                        + scope.people())
                .params(scope.params()).param("q", like(q)).query(Long.class).single();
    }

    List<ReportService.DepartmentFigures> departments(Scope scope) {
        return jdbc.sql("""
                        SELECT u.department_id, coalesce(u.department, 'Chưa có phòng ban') AS department,
                               count(*) FILTER (WHERE u.active) AS employees,
                               coalesce(sum(l.approved_days), 0) AS approved_leave_days,
                               coalesce(sum(l.pending), 0)::bigint AS pending_leave_requests,
                               coalesce(sum(t.tickets), 0)::bigint AS tickets
                        FROM user_directory u
                        LEFT JOIN (SELECT user_id, sum(total_days) FILTER (WHERE status = 'APPROVED') AS approved_days,
                                          count(*) FILTER (WHERE status = 'PENDING') AS pending
                                   FROM leave_requests WHERE start_date >= :from AND start_date < :to
                                   GROUP BY user_id) l ON l.user_id = u.id
                        LEFT JOIN (SELECT requester_id, count(*) AS tickets
                                   FROM it_tickets WHERE created_at >= :from AND created_at < :to
                                   GROUP BY requester_id) t ON t.requester_id = u.id
                        WHERE %s
                        GROUP BY u.department_id, u.department
                        ORDER BY employees DESC, department""".formatted(scope.people()))
                .params(scope.params()).query(ReportService.DepartmentFigures.class).list();
    }

    /** Tickets of the year per value of one column: status, category or priority. */
    Map<String, Long> ticketsBy(String column, Scope scope) {
        Map<String, Long> counts = new HashMap<>();
        jdbc.sql("""
                        SELECT t.%1$s AS name, count(*) AS total
                        FROM it_tickets t JOIN user_directory u ON u.id = t.requester_id
                        WHERE t.created_at >= :from AND t.created_at < :to%2$s
                        GROUP BY t.%1$s""".formatted(column, scope.department()))
                .params(scope.params()).query(GroupCount.class).list()
                .forEach(row -> counts.put(row.name(), row.total()));
        return counts;
    }

    TicketFigures ticketFigures(Scope scope) {
        return jdbc.sql("""
                        SELECT round(avg(extract(epoch FROM t.resolved_at - t.created_at)) / 3600, 1)::float8
                                   AS average_resolution_hours,
                               count(*) FILTER (WHERE t.priority = 'URGENT' AND t.status NOT IN ('RESOLVED', 'CLOSED'))
                                   AS open_urgent,
                               count(*) FILTER (WHERE p.proposed) AS ai_proposals,
                               count(*) FILTER (WHERE p.proposed AND t.ai_category = t.category) AS ai_agreeing,
                               count(*) FILTER (WHERE p.proposed
                                   AND (t.ai_category <> t.category OR t.ai_priority <> t.priority)) AS reclassified
                        FROM it_tickets t JOIN user_directory u ON u.id = t.requester_id
                        CROSS JOIN LATERAL (
                            SELECT coalesce(t.ai_category, 'UNCLASSIFIED') <> 'UNCLASSIFIED' AS proposed) p
                        WHERE t.created_at >= :from AND t.created_at < :to%s""".formatted(scope.department()))
                .params(scope.params()).query(TicketFigures.class).single();
    }

    private static String like(String q) {
        return "%" + (q == null ? "" : q.trim().toLowerCase(Locale.ROOT)) + "%";
    }
}
