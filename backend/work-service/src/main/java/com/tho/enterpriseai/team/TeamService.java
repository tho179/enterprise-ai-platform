package com.tho.enterpriseai.team;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.util.UUID;

/** The people a manager leads (TeamScope), with what each of them is waiting on. */
@Service
public class TeamService {

    /**
     * @param relation       DIRECT: the viewer is their direct manager; DEPARTMENT: the viewer heads
     *                       their department; ADMIN: an administrator, who leads everyone
     * @param confirmedHours confirmed hours from the first of this month until today
     */
    public record Member(UUID id, String fullName, String email, String position, String department,
                         String managerName, String relation, long openTasks, long tasksToAccept,
                         double pendingHours, double confirmedHours) {
    }

    private final TeamQueries queries;
    private final CurrentAccount currentAccount;
    private final Clock clock;

    public TeamService(TeamQueries queries, CurrentAccount currentAccount, Clock clock) {
        this.queries = queries;
        this.currentAccount = currentAccount;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public PageResponse<Member> members(String q, int page, int size) {
        User viewer = currentAccount.user();
        int wantedPage = Math.max(0, page);
        int wantedSize = Math.max(1, Math.min(size, 100));
        return new PageResponse<>(queries.members(viewer, q, LocalDate.now(clock), wantedPage, wantedSize),
                queries.count(viewer, q), wantedPage, wantedSize);
    }
}
