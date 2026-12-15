package com.tho.enterpriseai.team;

import com.tho.enterpriseai.user.User;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

/** One row per person the viewer leads, with what is waiting for the viewer, counted in PostgreSQL. */
@Repository
class TeamQueries {

    /** Active people other than administrators whose name or email matches :q; %s is TeamScope's rule. */
    private static final String PEOPLE = "%s AND u.active AND u.role <> 'ADMIN'"
            + " AND (lower(u.full_name) LIKE :q OR lower(u.email) LIKE :q)";

    private static final String MEMBERS = """
            SELECT u.id, u.full_name, u.email, u.position, u.department, m.full_name AS manager_name,
                   CASE WHEN u.manager_id = :viewer THEN 'DIRECT'
                        WHEN u.department_head_id = :viewer THEN 'DEPARTMENT' ELSE 'ADMIN' END AS relation,
                   (SELECT count(*) FROM work_tasks t
                     WHERE t.assignee_id = u.id AND t.status IN ('TODO', 'IN_PROGRESS')) AS open_tasks,
                   (SELECT count(*) FROM work_tasks t
                     WHERE t.assignee_id = u.id AND t.status = 'SUBMITTED') AS tasks_to_accept,
                   (SELECT coalesce(sum(e.hours), 0) FROM time_entries e
                     WHERE e.user_id = u.id AND e.status = 'PENDING') AS pending_hours,
                   (SELECT coalesce(sum(e.hours), 0) FROM time_entries e
                     WHERE e.user_id = u.id AND e.status = 'CONFIRMED'
                       AND e.work_date BETWEEN :monthStart AND :today) AS confirmed_hours
            FROM user_directory u
            LEFT JOIN user_directory m ON m.id = u.manager_id
            WHERE %s
            ORDER BY u.full_name, u.id LIMIT :size OFFSET :offset""";

    private static final RowMapper<TeamService.Member> ROW = (row, number) -> new TeamService.Member(
            row.getObject("id", UUID.class), row.getString("full_name"), row.getString("email"),
            row.getString("position"), row.getString("department"), row.getString("manager_name"),
            row.getString("relation"), row.getLong("open_tasks"), row.getLong("tasks_to_accept"),
            row.getDouble("pending_hours"), row.getDouble("confirmed_hours"));

    private final JdbcClient jdbc;

    TeamQueries(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    List<TeamService.Member> members(User viewer, String q, LocalDate today, int page, int size) {
        return jdbc.sql(MEMBERS.formatted(PEOPLE.formatted(TeamScope.sql(viewer))))
                .param("viewer", viewer.getId()).param("q", needle(q))
                .param("monthStart", today.withDayOfMonth(1)).param("today", today)
                .param("size", size).param("offset", (long) page * size)
                .query(ROW).list();
    }

    long count(User viewer, String q) {
        return jdbc.sql("SELECT count(*) FROM user_directory u WHERE " + PEOPLE.formatted(TeamScope.sql(viewer)))
                .param("viewer", viewer.getId()).param("q", needle(q))
                .query(Long.class).single();
    }

    private static String needle(String q) {
        return "%" + (q == null ? "" : q.trim().toLowerCase(Locale.ROOT)) + "%";
    }
}
