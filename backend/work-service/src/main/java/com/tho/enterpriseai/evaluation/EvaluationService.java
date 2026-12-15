package com.tho.enterpriseai.evaluation;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.AnswerRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationDetail;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationRow;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.Score;
import com.tho.enterpriseai.evaluation.EvaluationDtos.ScoreRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.ScoreRow;
import com.tho.enterpriseai.evaluation.EvaluationRepository.StatusCount;
import com.tho.enterpriseai.figures.FigureService;
import com.tho.enterpriseai.figures.Figures;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.ManagerRules;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.ObjectMapper;

import java.time.Clock;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Periodic evaluation. The administrator opens a period; each evaluation then goes
 * SELF (the employee assesses themselves) -> REVIEW (the manager scores, with the
 * system's figures beside) -> FEEDBACK (the employee reads and answers) -> DONE.
 *
 * The figures never turn into a score by themselves and no AI takes part: people
 * judge, the system shows what it counted. When the employee does not agree, the
 * manager may score once more. A closed period is read-only.
 */
@Service
public class EvaluationService {

    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final String MINE = "/evaluations";
    private static final String TEAM = "/evaluations/team";

    private final EvaluationPeriodRepository periods;
    private final EvaluationRepository evaluations;
    private final CriteriaService criteria;
    private final FigureService figures;
    private final UserRepository users;
    private final CurrentAccount currentAccount;
    private final TeamScope team;
    private final EventPublisher events;
    private final ObjectMapper json;
    private final Clock clock;

    public EvaluationService(EvaluationPeriodRepository periods, EvaluationRepository evaluations, CriteriaService criteria,
                             FigureService figures, UserRepository users, CurrentAccount currentAccount, TeamScope team,
                             EventPublisher events, ObjectMapper json, Clock clock) {
        this.periods = periods;
        this.evaluations = evaluations;
        this.criteria = criteria;
        this.figures = figures;
        this.users = users;
        this.currentAccount = currentAccount;
        this.team = team;
        this.events = events;
        this.json = json;
        this.clock = clock;
    }

    // ------------------------------------------------------------------ periods

    @Transactional(readOnly = true)
    public List<PeriodResponse> periods() {
        return periods.findAll(Sort.by(Sort.Direction.DESC, "endDate", "createdAt")).stream()
                .map(PeriodResponse::of).toList();
    }

    /** Opens the period with one evaluation for every active account except the administrators. */
    @Transactional
    public PeriodResponse open(PeriodRequest request) {
        if (request.endDate().isBefore(request.startDate()) || request.startDate().plusYears(1).isBefore(request.endDate())) {
            throw ApiException.badRequest("PERIOD_INVALID_RANGE", "Kỳ đánh giá phải kéo dài từ một ngày đến một năm.");
        }
        if (request.selfDue().isBefore(request.endDate()) || request.reviewDue().isBefore(request.selfDue())) {
            throw ApiException.badRequest("PERIOD_INVALID_DUE",
                    "Hạn tự đánh giá phải từ ngày kết thúc kỳ, hạn quản lý chấm phải từ hạn tự đánh giá.");
        }
        if (request.selfDue().isBefore(LocalDate.now(clock))) {
            throw ApiException.badRequest("PERIOD_DUE_IN_PAST", "Hạn tự đánh giá đã qua, vui lòng chọn lại.");
        }
        if (periods.existsByNameIgnoreCase(request.name().trim())) {
            throw ApiException.conflict("PERIOD_EXISTS", "Đã có kỳ đánh giá cùng tên.");
        }
        EvaluationPeriod period = periods.save(EvaluationPeriod.builder().name(request.name().trim())
                .startDate(request.startDate()).endDate(request.endDate())
                .selfDue(request.selfDue()).reviewDue(request.reviewDue())
                .status(EvaluationPeriod.OPEN).createdAt(LocalDateTime.now(clock)).build());

        Map<UUID, User> everyone = users.findAll().stream().collect(Collectors.toMap(User::getId, Function.identity()));
        Map<Optional<UUID>, List<EvaluationCriterion>> criteriaOf = everyone.values().stream()
                .map(person -> Optional.ofNullable(person.getDepartmentId())).distinct()
                .collect(Collectors.toMap(Function.identity(), department -> criteria.inForce(department.orElse(null))));
        evaluations.saveAll(everyone.values().stream()
                .filter(person -> person.isActive() && !TeamScope.isAdmin(person))
                .map(person -> blank(period, person,
                        TeamScope.leaderOf(person, id -> Optional.ofNullable(everyone.get(id))).orElse(null),
                        criteriaOf.get(Optional.ofNullable(person.getDepartmentId()))))
                .toList());
        events.publish(Events.NOTIFICATION_REQUESTED, new Events.NotificationRequested(null,
                List.of("EMPLOYEE", "IT_SUPPORT", "MANAGER"), "Mở kỳ đánh giá " + period.getName(),
                "Vui lòng tự đánh giá trước hết ngày " + period.getSelfDue().format(DAY) + ".", MINE));
        return PeriodResponse.of(period);
    }

    private static Evaluation blank(EvaluationPeriod period, User employee, User reviewer, List<EvaluationCriterion> rows) {
        Evaluation evaluation = Evaluation.builder().period(period).employee(employee).reviewer(reviewer)
                .status(Evaluation.SELF).build();
        rows.forEach(row -> evaluation.getScores().add(EvaluationScore.builder().evaluation(evaluation)
                .name(row.getName()).description(row.getDescription()).weight(row.getWeight())
                .sortOrder(row.getSortOrder()).build()));
        return evaluation;
    }

    @Transactional
    public PeriodResponse close(UUID id) {
        EvaluationPeriod period = periods.findById(id)
                .orElseThrow(() -> ApiException.notFound("Không tìm thấy kỳ đánh giá."));
        if (EvaluationPeriod.CLOSED.equals(period.getStatus())) {
            throw ApiException.conflict("PERIOD_CLOSED", "Kỳ đánh giá đã đóng.");
        }
        period.setStatus(EvaluationPeriod.CLOSED);
        period.setClosedAt(LocalDateTime.now(clock));
        return PeriodResponse.of(period);
    }

    // --------------------------------------------------------------- evaluations

    @Transactional(readOnly = true)
    public List<EvaluationRow> mine() {
        return evaluations.ofEmployee(currentAccount.user().getId()).stream().map(EvaluationRow::of).toList();
    }

    /** The people the viewer leads or was asked to score, in one period. */
    @Transactional(readOnly = true)
    public PageResponse<EvaluationRow> team(UUID periodId, String status, UUID departmentId, String q, int page, int size) {
        User viewer = currentAccount.user();
        String needle = q == null || q.isBlank() ? null : "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
        return PageResponse.of(evaluations.findAll((evaluation, query, builder) -> {
            Path<User> employee = evaluation.get("employee");
            List<Predicate> wanted = new ArrayList<>();
            wanted.add(builder.equal(evaluation.get("period").get("id"), periodId));
            wanted.add(TeamScope.leads(viewer, employee, builder));
            if (status != null) {
                wanted.add(builder.equal(evaluation.get("status"), status));
            }
            if (departmentId != null) {
                wanted.add(builder.equal(employee.get("departmentId"), departmentId));
            }
            if (needle != null) {
                wanted.add(builder.like(builder.lower(employee.get("fullName")), needle));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, PageRequest.of(Math.max(0, page), Math.max(1, Math.min(size, 100)), Sort.by("employee.fullName", "id"))),
                EvaluationRow::of);
    }

    @Transactional(readOnly = true)
    public List<StatusCount> progress(UUID periodId) {
        User viewer = currentAccount.user();
        return evaluations.progress(periodId, viewer.getId(), TeamScope.isAdmin(viewer));
    }

    @Transactional(readOnly = true)
    public EvaluationDetail detail(UUID id) {
        User viewer = currentAccount.user();
        Evaluation evaluation = find(id);
        if (!isEmployee(evaluation, viewer) && !TeamScope.leads(viewer, evaluation.getEmployee())) {
            throw ApiException.forbidden("Bạn không có quyền xem bản đánh giá này.");
        }
        return detail(evaluation, viewer);
    }

    @Transactional
    public EvaluationDetail assessSelf(UUID id, ScoreRequest request) {
        User employee = currentAccount.user();
        Evaluation evaluation = open(id);
        requireEmployee(evaluation, employee);
        requireStatus(Evaluation.SELF.equals(evaluation.getStatus()));
        fill(evaluation, request, EvaluationScore::setSelfScore);
        evaluation.setSelfComment(blankToNull(request.comment()));
        evaluation.setSelfSubmittedAt(LocalDateTime.now(clock));
        evaluation.setStatus(Evaluation.REVIEW);
        tellReviewer(evaluation, "Bản tự đánh giá mới",
                employee.getFullName() + " đã tự đánh giá kỳ " + evaluation.getPeriod().getName() + ".");
        return detail(evaluation, employee);
    }

    /** The manager's scores; the figures they saw are kept with them. */
    @Transactional
    public EvaluationDetail review(UUID id, ScoreRequest request) {
        User viewer = currentAccount.user();
        Evaluation evaluation = open(id);
        if (!isReviewer(evaluation, viewer)) {
            throw ApiException.forbidden("Bản đánh giá này do người khác chấm.");
        }
        if (Evaluation.SELF.equals(evaluation.getStatus()) && !selfIsOver(evaluation)) {
            throw ApiException.conflict("SELF_NOT_DONE", "Nhân viên còn hạn tự đánh giá đến hết ngày "
                    + evaluation.getPeriod().getSelfDue().format(DAY) + ".");
        }
        requireStatus(scoringIsOpen(evaluation));
        if (blankToNull(request.comment()) == null) {
            throw ApiException.badRequest("REVIEW_COMMENT_REQUIRED", "Vui lòng nhập nhận xét cho nhân viên.");
        }
        fill(evaluation, request, EvaluationScore::setManagerScore);
        evaluation.setFinalScore(Math.round(evaluation.getScores().stream()
                .mapToDouble(score -> score.getWeight() * score.getManagerScore()).sum()) / 100.0);
        evaluation.setManagerComment(request.comment().trim());
        evaluation.setReviewer(viewer);
        evaluation.setReviewedAt(LocalDateTime.now(clock));
        evaluation.setFigures(json.writeValueAsString(currentFigures(evaluation)));
        evaluation.setEmployeeAgrees(null);
        evaluation.setStatus(Evaluation.FEEDBACK);
        team.tell(evaluation.getEmployee(), "Đã có kết quả đánh giá", "Kỳ " + evaluation.getPeriod().getName()
                + ": mời bạn xem và phản hồi.", MINE);
        return detail(evaluation, viewer);
    }

    @Transactional
    public EvaluationDetail answer(UUID id, AnswerRequest request) {
        User employee = currentAccount.user();
        Evaluation evaluation = open(id);
        requireEmployee(evaluation, employee);
        requireStatus(Evaluation.FEEDBACK.equals(evaluation.getStatus()));
        String response = blankToNull(request.response());
        if (!request.agrees() && response == null) {
            throw ApiException.badRequest("ANSWER_REASON_REQUIRED", "Vui lòng nêu điều bạn chưa đồng ý.");
        }
        evaluation.setEmployeeAgrees(request.agrees());
        evaluation.setEmployeeResponse(response);
        evaluation.setRespondedAt(LocalDateTime.now(clock));
        evaluation.setStatus(Evaluation.DONE);
        if (!request.agrees()) {
            tellReviewer(evaluation, "Nhân viên chưa đồng ý kết quả đánh giá",
                    employee.getFullName() + ": " + response);
        }
        return detail(evaluation, employee);
    }

    // ------------------------------------------------------------------- helpers

    private static void fill(Evaluation evaluation, ScoreRequest request, BiConsumer<EvaluationScore, Integer> field) {
        Map<UUID, Integer> given = request.scores().stream()
                .collect(Collectors.toMap(Score::id, Score::score, (first, second) -> second));
        for (EvaluationScore score : evaluation.getScores()) {
            Integer value = given.get(score.getId());
            if (value == null) {
                throw ApiException.badRequest("SCORES_INCOMPLETE", "Vui lòng chấm điểm đủ các tiêu chí.");
            }
            field.accept(score, value);
        }
    }

    private EvaluationDetail detail(Evaluation evaluation, User viewer) {
        boolean kept = evaluation.getFigures() != null;
        return new EvaluationDetail(EvaluationRow.of(evaluation),
                evaluation.getScores().stream().map(ScoreRow::of).toList(),
                evaluation.getSelfComment(), evaluation.getSelfSubmittedAt(),
                evaluation.getManagerComment(), evaluation.getReviewedAt(),
                evaluation.getEmployeeResponse(), evaluation.getRespondedAt(),
                kept ? json.readValue(evaluation.getFigures(), Figures.class) : currentFigures(evaluation), kept,
                EvaluationPeriod.OPEN.equals(evaluation.getPeriod().getStatus())
                        && isReviewer(evaluation, viewer) && scoringIsOpen(evaluation));
    }

    private Figures currentFigures(Evaluation evaluation) {
        return figures.of(evaluation.getEmployee(), evaluation.getPeriod().getStartDate(),
                evaluation.getPeriod().getEndDate()).figures();
    }

    private Evaluation find(UUID id) {
        return evaluations.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy bản đánh giá."));
    }

    private Evaluation open(UUID id) {
        Evaluation evaluation = find(id);
        if (!EvaluationPeriod.OPEN.equals(evaluation.getPeriod().getStatus())) {
            throw ApiException.conflict("PERIOD_CLOSED", "Kỳ đánh giá đã đóng, chỉ còn xem được.");
        }
        return evaluation;
    }

    private static boolean isEmployee(Evaluation evaluation, User viewer) {
        return evaluation.getEmployee().getId().equals(viewer.getId());
    }

    /** The named reviewer; an administrator when there is none or that manager can no longer decide. */
    private static boolean isReviewer(Evaluation evaluation, User viewer) {
        User reviewer = evaluation.getReviewer();
        if (isEmployee(evaluation, viewer)) {
            return false;
        }
        return reviewer != null && reviewer.getId().equals(viewer.getId())
                || TeamScope.isAdmin(viewer) && !ManagerRules.isEffectiveManager(reviewer);
    }

    private boolean selfIsOver(Evaluation evaluation) {
        return LocalDate.now(clock).isAfter(evaluation.getPeriod().getSelfDue());
    }

    private boolean scoringIsOpen(Evaluation evaluation) {
        return switch (evaluation.getStatus()) {
            case Evaluation.REVIEW -> true;
            case Evaluation.SELF -> selfIsOver(evaluation);
            case Evaluation.DONE -> Boolean.FALSE.equals(evaluation.getEmployeeAgrees());
            default -> false;
        };
    }

    private static void requireEmployee(Evaluation evaluation, User viewer) {
        if (!isEmployee(evaluation, viewer)) {
            throw ApiException.forbidden("Đây không phải bản đánh giá của bạn.");
        }
    }

    private static void requireStatus(boolean expected) {
        if (!expected) {
            throw ApiException.conflict("EVALUATION_STATE_CHANGED", "Bản đánh giá đã sang bước khác, vui lòng tải lại.");
        }
    }

    private void tellReviewer(Evaluation evaluation, String title, String body) {
        User reviewer = evaluation.getReviewer();
        if (ManagerRules.isEffectiveManager(reviewer)) {
            team.tell(reviewer, title, body, TEAM);
        } else {
            team.tellAdmins(title, body, TEAM);
        }
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }
}
