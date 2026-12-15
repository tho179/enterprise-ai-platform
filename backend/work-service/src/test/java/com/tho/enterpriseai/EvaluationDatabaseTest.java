package com.tho.enterpriseai;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.evaluation.CriteriaService;
import com.tho.enterpriseai.evaluation.EvaluationDtos.AnswerRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.CriteriaRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.Criterion;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationDetail;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationRow;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.Score;
import com.tho.enterpriseai.evaluation.EvaluationDtos.ScoreRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.ScoreRow;
import com.tho.enterpriseai.evaluation.EvaluationService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.junit.jupiter.api.function.Executable;
import org.springframework.beans.factory.annotation.Autowired;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** An evaluation period from opening to closing: who may do what, and when. */
@EnabledIfEnvironmentVariable(named = "SERVICE_DB_TESTS", matches = "true")
class EvaluationDatabaseTest extends WorkFixtures {

    @Autowired
    private EvaluationService service;
    @Autowired
    private CriteriaService criteria;

    @BeforeEach
    void setUp() {
        people();
    }

    private static PeriodRequest period() {
        return new PeriodRequest("Quý 4 thử", LocalDate.parse("2026-10-01"), LocalDate.parse("2026-12-10"),
                LocalDate.parse("2026-12-15"), LocalDate.parse("2026-12-20"));
    }

    private UUID opened() {
        signIn(admin);
        UUID id = service.open(period()).id();
        db.flush();
        db.clear();
        return id;
    }

    private UUID evaluationOf(UUID periodId, String name) {
        signIn(admin);
        return service.team(periodId, null, null, name, 0, 10).content().get(0).id();
    }

    private static ScoreRequest all(EvaluationDetail detail, int score, String comment) {
        return new ScoreRequest(detail.scores().stream().map(row -> new Score(row.id(), score)).toList(), comment);
    }

    private static void refused(String code, Executable call) {
        assertEquals(code, assertThrows(ApiException.class, call).getCode());
    }

    @Test
    void openingAPeriodGivesEveryoneAnEvaluationWithTheirDepartmentsCriteriaAndReviewer() {
        signIn(head);                                  // heads the sales department
        refused("CRITERIA_WEIGHTS", () -> criteria.replace(new CriteriaRequest(SALES, List.of(new Criterion("Doanh số", null, 90)))));
        criteria.replace(new CriteriaRequest(SALES, List.of(new Criterion("Doanh số", null, 70), new Criterion("Chăm sóc khách", null, 30))));
        refused("FORBIDDEN", () -> criteria.replace(new CriteriaRequest(null, List.of(new Criterion("x", null, 100)))));
        assertTrue(criteria.get(UUID.randomUUID()).inherited());

        UUID periodId = opened();
        List<EvaluationRow> rows = service.team(periodId, null, null, null, 0, 50).content();
        assertTrue(rows.stream().noneMatch(row -> row.employee().fullName().equals("Quản trị")));
        assertEquals("Hà", reviewer(rows, "An"));
        assertEquals("Trưởng phòng", reviewer(rows, "Hà"));
        assertNull(reviewer(rows, "Bình"));            // no manager and no department: the administrators
        assertEquals(List.of("Doanh số", "Chăm sóc khách"),
                service.detail(evaluationOf(periodId, "An")).scores().stream().map(ScoreRow::name).toList());
        assertEquals(4, service.detail(evaluationOf(periodId, "Bình")).scores().size());
        refused("PERIOD_EXISTS", () -> service.open(period()));
    }

    private static String reviewer(List<EvaluationRow> rows, String name) {
        return rows.stream().filter(row -> row.employee().fullName().equals(name)).findFirst().orElseThrow().reviewerName();
    }

    @Test
    void fromSelfAssessmentToTheEmployeesAnswer() {
        UUID id = evaluationOf(opened(), "An");
        signIn(manager);
        EvaluationDetail blank = service.detail(id);
        assertFalse(blank.canReview());
        refused("SELF_NOT_DONE", () -> service.review(id, all(blank, 4, "tốt")));

        signIn(employee);
        refused("SCORES_INCOMPLETE", () -> service.assessSelf(id,
                new ScoreRequest(List.of(new Score(blank.scores().get(0).id(), 4)), null)));
        service.assessSelf(id, all(blank, 5, "Đạt chỉ tiêu"));
        refused("EVALUATION_STATE_CHANGED", () -> service.answer(id, new AnswerRequest(true, null)));

        signIn(head);                                  // sees the department but does not score in Hà's place
        assertFalse(service.detail(id).canReview());
        refused("FORBIDDEN", () -> service.review(id, all(blank, 4, "tốt")));
        signIn(outsider);
        refused("FORBIDDEN", () -> service.detail(id));

        signIn(manager);
        assertTrue(service.detail(id).canReview());
        refused("REVIEW_COMMENT_REQUIRED", () -> service.review(id, all(blank, 4, " ")));
        List<ScoreRow> rows = blank.scores();          // weights 40, 30, 20, 10
        EvaluationDetail scored = service.review(id, new ScoreRequest(List.of(new Score(rows.get(0).id(), 5),
                new Score(rows.get(1).id(), 4), new Score(rows.get(2).id(), 3), new Score(rows.get(3).id(), 2)), "Cần chủ động hơn"));
        assertEquals(4.0, scored.summary().finalScore());
        assertTrue(scored.figuresFinal());
        assertEquals(51 * 8, scored.figures().requiredHours());   // 1 Oct to 10 Dec 2026, no holiday entered

        signIn(employee);
        refused("ANSWER_REASON_REQUIRED", () -> service.answer(id, new AnswerRequest(false, null)));
        assertEquals("DONE", service.answer(id, new AnswerRequest(false, "Thiếu dự án tháng 11")).summary().status());
        signIn(manager);                               // disagreement: the manager may look again
        assertEquals("FEEDBACK", service.review(id, all(blank, 4, "Đã tính thêm dự án")).summary().status());
        signIn(employee);
        assertEquals("DONE", service.answer(id, new AnswerRequest(true, null)).summary().status());
        signIn(manager);
        refused("EVALUATION_STATE_CHANGED", () -> service.review(id, all(blank, 1, "đổi ý")));
        assertEquals(1, service.progress(service.detail(id).summary().period().id()).stream()
                .filter(count -> count.status().equals("DONE")).findFirst().orElseThrow().total());
    }

    @Test
    void theManagerScoresWithoutASelfAssessmentOnceItIsOverdueAndAClosedPeriodIsReadOnly() {
        UUID periodId = opened();
        UUID id = evaluationOf(periodId, "An");
        today("2026-12-16T08:00:00");
        signIn(manager);
        EvaluationDetail overdue = service.detail(id);
        assertTrue(overdue.canReview());
        assertEquals("FEEDBACK", service.review(id, all(overdue, 3, "chưa tự đánh giá")).summary().status());

        signIn(admin);
        PeriodResponse closed = service.close(periodId);
        assertEquals("CLOSED", closed.status());
        refused("PERIOD_CLOSED", () -> service.close(periodId));
        signIn(employee);
        refused("PERIOD_CLOSED", () -> service.answer(id, new AnswerRequest(true, null)));
        assertEquals(3.0, service.detail(id).summary().finalScore());
        assertEquals(1, service.mine().size());
    }
}
