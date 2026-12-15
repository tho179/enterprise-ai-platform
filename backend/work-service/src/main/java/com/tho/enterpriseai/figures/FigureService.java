package com.tho.enterpriseai.figures;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.figures.FigureQueries.Scope;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.util.UUID;

/** Working time and results per person: everyone sees their own, a manager the people they lead. */
@Service
public class FigureService {

    public record PersonFigures(UUID userId, String fullName, String position, String department, Figures figures) {
    }

    private final FigureQueries queries;
    private final CurrentAccount currentAccount;
    private final Clock clock;

    public FigureService(FigureQueries queries, CurrentAccount currentAccount, Clock clock) {
        this.queries = queries;
        this.currentAccount = currentAccount;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public PersonFigures mine(LocalDate from, LocalDate to) {
        return of(currentAccount.user(), from, to);
    }

    /** One person's figures; the caller has checked who may see them. */
    @Transactional(readOnly = true)
    public PersonFigures of(User person, LocalDate from, LocalDate to) {
        checkRange(from, to);
        return queries.people(new Scope(person, true, null, null), from, to, LocalDate.now(clock), 0, 1).get(0);
    }

    @Transactional(readOnly = true)
    public PageResponse<PersonFigures> team(LocalDate from, LocalDate to, UUID departmentId, String q, int page, int size) {
        checkRange(from, to);
        Scope scope = new Scope(currentAccount.user(), false, departmentId, q);
        int wantedPage = Math.max(0, page);
        int wantedSize = Math.max(1, Math.min(size, 100));
        return new PageResponse<>(queries.people(scope, from, to, LocalDate.now(clock), wantedPage, wantedSize),
                queries.count(scope), wantedPage, wantedSize);
    }

    private static void checkRange(LocalDate from, LocalDate to) {
        if (to.isBefore(from) || from.plusYears(1).isBefore(to)) {
            throw ApiException.badRequest("FIGURES_INVALID_RANGE", "Khoảng thời gian không hợp lệ (tối đa một năm).");
        }
    }
}
