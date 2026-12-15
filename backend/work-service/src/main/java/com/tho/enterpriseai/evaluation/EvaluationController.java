package com.tho.enterpriseai.evaluation;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.AnswerRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.CriteriaRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.CriteriaResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationDetail;
import com.tho.enterpriseai.evaluation.EvaluationDtos.EvaluationRow;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.PeriodResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.ScoreRequest;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/evaluations")
public class EvaluationController {

    private final EvaluationService service;
    private final CriteriaService criteria;

    public EvaluationController(EvaluationService service, CriteriaService criteria) {
        this.service = service;
        this.criteria = criteria;
    }

    @GetMapping("/criteria")
    public CriteriaResponse criteria(@RequestParam(required = false) UUID departmentId) {
        return criteria.get(departmentId);
    }

    @PutMapping("/criteria")
    public CriteriaResponse replaceCriteria(@Valid @RequestBody CriteriaRequest request) {
        return criteria.replace(request);
    }

    @GetMapping("/periods")
    public List<PeriodResponse> periods() {
        return service.periods();
    }

    @PostMapping("/periods")
    @ResponseStatus(HttpStatus.CREATED)
    public PeriodResponse open(@Valid @RequestBody PeriodRequest request) {
        return service.open(request);
    }

    @PatchMapping("/periods/{id}/close")
    public PeriodResponse close(@PathVariable UUID id) {
        return service.close(id);
    }

    @GetMapping("/periods/{id}/progress")
    public List<EvaluationRepository.StatusCount> progress(@PathVariable UUID id) {
        return service.progress(id);
    }

    @GetMapping("/mine")
    public List<EvaluationRow> mine() {
        return service.mine();
    }

    @GetMapping
    public PageResponse<EvaluationRow> team(
            @RequestParam UUID periodId,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) UUID departmentId,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return service.team(periodId, status, departmentId, q, page, size);
    }

    @GetMapping("/{id}")
    public EvaluationDetail detail(@PathVariable UUID id) {
        return service.detail(id);
    }

    @PatchMapping("/{id}/self")
    public EvaluationDetail assessSelf(@PathVariable UUID id, @Valid @RequestBody ScoreRequest request) {
        return service.assessSelf(id, request);
    }

    @PatchMapping("/{id}/review")
    public EvaluationDetail review(@PathVariable UUID id, @Valid @RequestBody ScoreRequest request) {
        return service.review(id, request);
    }

    @PatchMapping("/{id}/answer")
    public EvaluationDetail answer(@PathVariable UUID id, @Valid @RequestBody AnswerRequest request) {
        return service.answer(id, request);
    }
}
