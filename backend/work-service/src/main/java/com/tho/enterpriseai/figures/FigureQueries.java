package com.tho.enterpriseai.figures;

import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.timesheet.WorkCalendar;
import com.tho.enterpriseai.user.User;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * Adds up the figures in PostgreSQL, for one page of people at a time. The period
 * is counted up to today, so a running month does not show hours still to come
 * as missing, and from the day the account was created.
 */
@Repository
class FigureQueries {

    /** Whose figures: the people the viewer leads, or only the viewer. */
    record Scope(User viewer, boolean onlyViewer, UUID departmentId, String q) {

        private String people() {
            if (onlyViewer) {
                return "u.id = :viewer";
            }
            return TeamScope.sql(viewer) + " AND u.active AND u.role <> 'ADMIN' AND lower(u.full_name) LIKE :q"
                    + (departmentId == null ? "" : " AND u.department_id = :department");
        }

        private Map<String, Object> params() {
            Map<String, Object> params = new HashMap<>();
            params.put("viewer", viewer.getId());
            params.put("q", "%" + (q == null ? "" : q.trim().toLowerCase(Locale.ROOT)) + "%");
            params.put("department", departmentId);
            return params;
        }
    }

    private static final String PERSON_FIGURES = """
            WITH people AS (
                SELECT u.id, u.full_name, u.position, u.department, u.created_at::date AS since
                FROM user_directory u WHERE %s
                ORDER BY u.full_name, u.id LIMIT :size OFFSET :offset
            )
            SELECT p.id AS user_id, p.full_name, p.position, p.department,
                   coalesce(days.required_hours, 0) AS required_hours,
                   coalesce(hours.confirmed, 0) AS confirmed_hours, coalesce(hours.pending, 0) AS pending_hours,
                   due.total AS tasks_due, due.on_time AS tasks_on_time,
                   finished.total AS tasks_done, coalesce(finished.estimated, 0) AS estimated_hours,
                   coalesce(finished.actual, 0) AS actual_hours,
                   handled.total AS tickets_resolved, handled.reopened AS tickets_reopened,
                   handled.average_hours AS average_handling_hours
            FROM people p
            CROSS JOIN LATERAL (
                SELECT count(*) * :hoursPerDay AS required_hours
                FROM generate_series(greatest(CAST(:from AS date), p.since)::timestamp,
                                     least(CAST(:to AS date), CAST(:today AS date))::timestamp, interval '1 day') d(day)
                WHERE extract(isodow FROM d.day) < 6
                  AND NOT EXISTS (SELECT 1 FROM public_holidays h WHERE h.day = d.day::date)
                  AND NOT EXISTS (SELECT 1 FROM approved_leaves l
                                  WHERE l.user_id = p.id AND d.day::date BETWEEN l.start_date AND l.end_date)
            ) days
            CROSS JOIN LATERAL (
                SELECT sum(e.hours) FILTER (WHERE e.status = 'CONFIRMED') AS confirmed,
                       sum(e.hours) FILTER (WHERE e.status = 'PENDING') AS pending
                FROM time_entries e WHERE e.user_id = p.id AND e.work_date BETWEEN :from AND :to
            ) hours
            CROSS JOIN LATERAL (
                SELECT count(*) AS total,
                       count(*) FILTER (WHERE t.submitted_at::date <= t.due_date) AS on_time
                FROM work_tasks t
                WHERE t.assignee_id = p.id AND t.status <> 'CANCELLED' AND t.due_date BETWEEN :from AND :to
                  AND (t.due_date < CAST(:today AS date) OR t.submitted_at IS NOT NULL)
            ) due
            CROSS JOIN LATERAL (
                SELECT count(*) AS total, sum(t.estimated_hours) AS estimated,
                       sum((SELECT sum(e.hours) FROM time_entries e
                            WHERE e.task_id = t.id AND e.status = 'CONFIRMED')) AS actual
                FROM work_tasks t
                WHERE t.assignee_id = p.id AND t.status = 'DONE' AND t.completed_at::date BETWEEN :from AND :to
            ) finished
            CROSS JOIN LATERAL (
                SELECT count(*) AS total, count(*) FILTER (WHERE k.reopen_count > 0) AS reopened,
                       round(avg(extract(epoch FROM k.resolved_at - k.assigned_at)) / 3600, 1)::float8 AS average_hours
                FROM handled_tickets k
                WHERE k.assignee_id = p.id AND k.resolved_at::date BETWEEN :from AND :to
            ) handled
            ORDER BY p.full_name, p.id""";

    private static final RowMapper<FigureService.PersonFigures> ROW = (row, number) -> new FigureService.PersonFigures(
            row.getObject("user_id", UUID.class), row.getString("full_name"), row.getString("position"),
            row.getString("department"),
            new Figures(row.getDouble("required_hours"), row.getDouble("confirmed_hours"), row.getDouble("pending_hours"),
                    row.getLong("tasks_due"), row.getLong("tasks_on_time"), row.getLong("tasks_done"),
                    row.getDouble("estimated_hours"), row.getDouble("actual_hours"),
                    row.getLong("tickets_resolved"), row.getLong("tickets_reopened"),
                    (Double) row.getObject("average_handling_hours")));

    private final JdbcClient jdbc;

    FigureQueries(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    List<FigureService.PersonFigures> people(Scope scope, LocalDate from, LocalDate to, LocalDate today, int page, int size) {
        return jdbc.sql(PERSON_FIGURES.formatted(scope.people()))
                .params(scope.params())
                .param("from", from).param("to", to).param("today", today)
                .param("hoursPerDay", WorkCalendar.HOURS_PER_DAY)
                .param("size", size).param("offset", (long) page * size)
                .query(ROW).list();
    }

    long count(Scope scope) {
        return jdbc.sql("SELECT count(*) FROM user_directory u WHERE " + scope.people())
                .params(scope.params()).query(Long.class).single();
    }
}
