package com.tho.enterpriseai.team;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.user.ManagerRules;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Stream;

/**
 * Who leads whom. A manager leads their direct reports and, as head of a
 * department, everyone in it; an administrator leads everyone. Nobody leads
 * themselves, so nobody assigns, confirms or scores their own work.
 */
@Component
public class TeamScope {

    private static final String ADMIN = "ADMIN";

    private final UserRepository users;
    private final EventPublisher events;

    public TeamScope(UserRepository users, EventPublisher events) {
        this.users = users;
        this.events = events;
    }

    public static boolean isAdmin(User user) {
        return ADMIN.equals(user.getRole());
    }

    public static boolean leads(User viewer, User person) {
        if (viewer.getId().equals(person.getId())) {
            return false;
        }
        return isAdmin(viewer) || ("MANAGER".equals(viewer.getRole())
                && (viewer.getId().equals(person.getManagerId()) || viewer.getId().equals(person.getDepartmentHeadId())));
    }

    /** The same rule as {@link #leads} for a JPA query. */
    public static Predicate leads(User viewer, Path<User> person, CriteriaBuilder builder) {
        Predicate notSelf = builder.notEqual(person.get("id"), viewer.getId());
        return isAdmin(viewer) ? notSelf : builder.and(notSelf, builder.or(
                builder.equal(person.get("managerId"), viewer.getId()),
                builder.equal(person.get("departmentHeadId"), viewer.getId())));
    }

    /** The same rule for SQL over {@code user_directory u}, with the parameter {@code :viewer}. */
    public static String sql(User viewer) {
        return isAdmin(viewer) ? "u.id <> :viewer"
                : "u.id <> :viewer AND (u.manager_id = :viewer OR u.department_head_id = :viewer)";
    }

    /** The direct manager while they can still decide, else the head of the department; empty = the administrators. */
    public static Optional<User> leaderOf(User person, Function<UUID, Optional<User>> find) {
        return Stream.of(Optional.ofNullable(person.getManagerId()), Optional.ofNullable(person.getDepartmentHeadId()))
                .flatMap(Optional::stream)
                .filter(leaderId -> !leaderId.equals(person.getId()))
                .flatMap(leaderId -> find.apply(leaderId).stream())
                .filter(ManagerRules::isEffectiveManager)
                .findFirst();
    }

    /** Who confirms this person's hours and decides on their work; empty = the administrators. */
    public Optional<User> leaderOf(User person) {
        return leaderOf(person, users::findById);
    }

    /** workplace-service delivers it (NotificationRequests); sent with the transaction that caused it. */
    public void tell(User person, String title, String body, String href) {
        events.publish(Events.NOTIFICATION_REQUESTED,
                new Events.NotificationRequested(person.getId(), null, title, body, href));
    }

    public void tellLeader(User person, String title, String body, String href) {
        leaderOf(person, users::findById).ifPresentOrElse(leader -> tell(leader, title, body, href),
                () -> tellAdmins(title, body, href));
    }

    public void tellAdmins(String title, String body, String href) {
        events.publish(Events.NOTIFICATION_REQUESTED,
                new Events.NotificationRequested(null, List.of(ADMIN), title, body, href));
    }
}
