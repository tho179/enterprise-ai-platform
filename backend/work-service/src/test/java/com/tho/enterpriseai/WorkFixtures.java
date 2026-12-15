package com.tho.enterpriseai;

import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import jakarta.persistence.EntityManager;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Primary;
import org.springframework.stereotype.Component;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.UUID;

import static org.mockito.Mockito.when;

/**
 * People and "today" (Friday 11 December 2026) for the tests that run on a real
 * PostgreSQL (SERVICE_DB_TESTS=true, see ServiceStartsTest); every test rolls back.
 */
@SpringBootTest
@Import(WorkFixtures.SettableClock.class)
@Transactional
abstract class WorkFixtures {

    /** The services' clock, moved by {@link #today}. */
    @Primary
    @Component
    static class SettableClock extends Clock {

        private Instant now = Instant.now();

        @Override
        public ZoneId getZone() {
            return ZoneId.of("Asia/Ho_Chi_Minh");
        }

        @Override
        public Clock withZone(ZoneId zone) {
            return Clock.fixed(now, zone);
        }

        @Override
        public Instant instant() {
            return now;
        }
    }

    static final UUID SALES = UUID.randomUUID();

    @Autowired
    EntityManager db;
    @MockitoBean
    CurrentAccount currentAccount;
    @Autowired
    SettableClock clock;

    User admin;
    User head;
    User manager;
    User employee;
    User outsider;
    User support;

    void people() {
        today("2026-12-11T09:00:00");
        admin = person("Quản trị", "ADMIN", null, null, null);
        head = person("Trưởng phòng", "MANAGER", null, null, null);
        manager = person("Hà", "MANAGER", null, SALES, head);
        employee = person("An", "EMPLOYEE", manager, SALES, head);
        outsider = person("Bình", "EMPLOYEE", null, null, null);
        support = person("Long", "IT_SUPPORT", manager, null, null);
    }

    void today(String dateTime) {
        clock.now = LocalDateTime.parse(dateTime).atZone(clock.getZone()).toInstant();
    }

    User person(String name, String role, User manager, UUID departmentId, User departmentHead) {
        User user = User.builder().id(UUID.randomUUID()).fullName(name).email(UUID.randomUUID() + "@congty.vn")
                .role(role).active(true).managerId(manager == null ? null : manager.getId())
                .departmentId(departmentId).department(departmentId == null ? null : "Phòng Kinh doanh")
                .departmentHeadId(departmentHead == null ? null : departmentHead.getId())
                .createdAt(LocalDateTime.parse("2026-01-05T08:00:00")).build();
        db.persist(user);
        return user;
    }

    void signIn(User user) {
        db.flush();
        when(currentAccount.user()).thenReturn(user);
    }
}
