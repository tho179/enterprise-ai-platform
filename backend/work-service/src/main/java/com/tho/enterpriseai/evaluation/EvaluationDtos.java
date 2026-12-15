package com.tho.enterpriseai.evaluation;

import com.tho.enterpriseai.figures.Figures;
import com.tho.enterpriseai.team.PeopleController.Person;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

public final class EvaluationDtos {

    private EvaluationDtos() {
    }

    public record Criterion(
            @NotBlank(message = "Vui lòng nhập tên tiêu chí.")
            @Size(max = 200, message = "Tên tiêu chí tối đa 200 ký tự.") String name,
            @Size(max = 500, message = "Mô tả tối đa 500 ký tự.") String description,
            @NotNull(message = "Vui lòng nhập trọng số.")
            @Min(value = 1, message = "Trọng số từ 1 đến 100.")
            @Max(value = 100, message = "Trọng số từ 1 đến 100.") Integer weight
    ) {
    }

    /** An empty list removes the department's own criteria; it then uses the company's. */
    public record CriteriaRequest(UUID departmentId,
                                  @NotNull @Size(max = 12, message = "Tối đa 12 tiêu chí.") List<@Valid Criterion> criteria) {
    }

    public record CriteriaResponse(UUID departmentId, boolean inherited, boolean canEdit, List<Criterion> criteria) {
    }

    public record PeriodRequest(
            @NotBlank(message = "Vui lòng nhập tên kỳ đánh giá.")
            @Size(max = 120, message = "Tên kỳ tối đa 120 ký tự.") String name,
            @NotNull(message = "Vui lòng chọn ngày bắt đầu kỳ.") LocalDate startDate,
            @NotNull(message = "Vui lòng chọn ngày kết thúc kỳ.") LocalDate endDate,
            @NotNull(message = "Vui lòng chọn hạn tự đánh giá.") LocalDate selfDue,
            @NotNull(message = "Vui lòng chọn hạn quản lý chấm.") LocalDate reviewDue
    ) {
    }

    public record PeriodResponse(UUID id, String name, LocalDate startDate, LocalDate endDate, LocalDate selfDue,
                                 LocalDate reviewDue, String status) {

        static PeriodResponse of(EvaluationPeriod period) {
            return new PeriodResponse(period.getId(), period.getName(), period.getStartDate(), period.getEndDate(),
                    period.getSelfDue(), period.getReviewDue(), period.getStatus());
        }
    }

    /** One score per criterion of the evaluation, in any order. */
    public record ScoreRequest(@NotEmpty(message = "Vui lòng chấm điểm đủ các tiêu chí.") List<@Valid Score> scores,
                               @Size(max = 2000, message = "Nhận xét tối đa 2000 ký tự.") String comment) {
    }

    public record Score(@NotNull(message = "Thiếu tiêu chí.") UUID id,
                        @NotNull(message = "Vui lòng chấm điểm đủ các tiêu chí.")
                        @Min(value = 1, message = "Điểm từ 1 đến 5.")
                        @Max(value = 5, message = "Điểm từ 1 đến 5.") Integer score) {
    }

    public record AnswerRequest(@NotNull(message = "Vui lòng chọn đồng ý hoặc chưa đồng ý.") Boolean agrees,
                                @Size(max = 2000, message = "Ý kiến tối đa 2000 ký tự.") String response) {
    }

    /** One line of a list. */
    public record EvaluationRow(UUID id, PeriodResponse period, Person employee, String reviewerName, String status,
                                Double finalScore, Boolean employeeAgrees) {

        static EvaluationRow of(Evaluation evaluation) {
            return new EvaluationRow(evaluation.getId(), PeriodResponse.of(evaluation.getPeriod()),
                    Person.of(evaluation.getEmployee()),
                    evaluation.getReviewer() == null ? null : evaluation.getReviewer().getFullName(),
                    evaluation.getStatus(), evaluation.getFinalScore(), evaluation.getEmployeeAgrees());
        }
    }

    public record ScoreRow(UUID id, String name, String description, int weight, Integer selfScore, Integer managerScore) {

        static ScoreRow of(EvaluationScore score) {
            return new ScoreRow(score.getId(), score.getName(), score.getDescription(), score.getWeight(),
                    score.getSelfScore(), score.getManagerScore());
        }
    }

    /**
     * @param figuresFinal the figures are the ones the manager scored with; otherwise they are counted now
     * @param canReview    the viewer may score at this moment
     */
    public record EvaluationDetail(EvaluationRow summary, List<ScoreRow> scores, String selfComment,
                                   LocalDateTime selfSubmittedAt, String managerComment, LocalDateTime reviewedAt,
                                   String employeeResponse, LocalDateTime respondedAt, Figures figures,
                                   boolean figuresFinal, boolean canReview) {
    }
}
