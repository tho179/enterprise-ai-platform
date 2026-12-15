package com.tho.enterpriseai.document;

import com.tho.enterpriseai.document.dto.DocumentGovernanceDto;
import com.tho.enterpriseai.document.dto.PendingReviewDto;
import com.tho.enterpriseai.document.dto.RelationRequest;
import com.tho.enterpriseai.document.dto.UploadTicketDto;
import com.tho.enterpriseai.document.dto.VersionComparisonDto;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

/** Review queue, labels and lifecycle of documents (DocumentReviewService, ADR 0003). */
@RestController
@RequestMapping("/api/documents")
public class DocumentReviewController {

    private final DocumentReviewService reviewService;
    private final DocumentComparisonService comparisons;

    public DocumentReviewController(DocumentReviewService reviewService, DocumentComparisonService comparisons) {
        this.reviewService = reviewService;
        this.comparisons = comparisons;
    }

    public record ReviewRequest(String note) {
    }

    public record LabelsRequest(
            String authority,
            String domain,
            String sensitivity,
            String ownerEmail,
            LocalDate nextReviewDate
    ) {
    }

    @GetMapping("/reviews/pending")
    public List<PendingReviewDto> pending() {
        return reviewService.pending();
    }

    @PostMapping("/versions/{versionId}/approve")
    public ResponseEntity<UploadTicketDto> approve(
            @PathVariable UUID versionId,
            @RequestBody(required = false) ReviewRequest request
    ) {
        return ResponseEntity.status(HttpStatus.ACCEPTED)
                .body(reviewService.approve(versionId, request == null ? null : request.note()));
    }

    @PostMapping("/versions/{versionId}/reject")
    public ResponseEntity<Void> reject(@PathVariable UUID versionId, @RequestBody ReviewRequest request) {
        reviewService.reject(versionId, request.note());
        return ResponseEntity.noContent().build();
    }

    /** What the upload turned out to be (ADR 0021); the service checks who may see and decide. */
    @GetMapping("/versions/{versionId}/comparison")
    public VersionComparisonDto comparison(@PathVariable UUID versionId) {
        return comparisons.get(versionId);
    }

    @PostMapping("/versions/{versionId}/comparison")
    public VersionComparisonDto compareAgain(@PathVariable UUID versionId) {
        return comparisons.compareAgain(versionId);
    }

    @PutMapping("/versions/{versionId}/relation")
    public VersionComparisonDto choose(@PathVariable UUID versionId, @RequestBody RelationRequest request) {
        return comparisons.choose(versionId, request.relation(), request.targetId());
    }

    @PatchMapping("/{id}/labels")
    public DocumentGovernanceDto labels(@PathVariable UUID id, @RequestBody LabelsRequest request) {
        return reviewService.updateLabels(id, request.authority(), request.domain(), request.sensitivity(),
                request.ownerEmail(), request.nextReviewDate());
    }

    @PostMapping("/{id}/retire")
    public DocumentGovernanceDto retire(@PathVariable UUID id) {
        return reviewService.retire(id);
    }

    @PostMapping("/{id}/restore")
    public DocumentGovernanceDto restore(@PathVariable UUID id) {
        return reviewService.restore(id);
    }
}
