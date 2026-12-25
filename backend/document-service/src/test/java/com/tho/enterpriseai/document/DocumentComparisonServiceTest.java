package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.document.AiCompareClient.Candidate;
import com.tho.enterpriseai.document.AiCompareClient.Changes;
import com.tho.enterpriseai.document.AiCompareClient.Comparison;
import com.tho.enterpriseai.document.dto.VersionComparisonDto;
import com.tho.enterpriseai.security.CurrentUser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** What an upload turned out to be: who sees it, who decides, and what approval waits for (ADR 0021). */
class DocumentComparisonServiceTest {

    private static final String OLD = "doc-old";

    private final DocumentRepository documents = mock(DocumentRepository.class);
    private final DocumentVersionRepository versions = mock(DocumentVersionRepository.class);
    private final DocumentChunkRepository chunks = mock(DocumentChunkRepository.class);
    private final AiCompareClient ai = mock(AiCompareClient.class);
    private final CurrentUser user = mock(CurrentUser.class);
    private final DocumentComparisonService service = new DocumentComparisonService(
            documents, versions, chunks, ai, JsonMapper.builder().build(), user);

    private final UUID uploader = UUID.randomUUID();
    private DocumentEntity document;
    private DocumentVersionEntity version;

    @BeforeEach
    void setUp() {
        document = document("Quy chế chi tiêu 2026", "*");
        version = pendingVersion(document);
        as("MANAGER", uploader);
        when(user.fullName()).thenReturn("Lê Văn Quản Lý");
    }

    private void as(String role, UUID id) {
        when(user.role()).thenReturn(role);
        when(user.id()).thenReturn(id);
    }

    private DocumentEntity document(String title, String roles) {
        DocumentEntity entity = DocumentEntity.builder().id(UUID.randomUUID()).documentCode("D").title(title)
                .allowedRoles(roles).build();
        when(documents.findById(entity.getId())).thenReturn(Optional.of(entity));
        return entity;
    }

    private DocumentVersionEntity pendingVersion(DocumentEntity owner) {
        DocumentVersionEntity entity = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(owner.getId())
                .versionNumber(1).status("INGESTED").current(true).createdById(uploader)
                .reviewStatus(DocumentLabels.REVIEW_PENDING).build();
        when(versions.findById(entity.getId())).thenReturn(Optional.of(entity));
        when(versions.findByDocumentId(owner.getId())).thenReturn(List.of(entity));
        return entity;
    }

    private static Candidate candidate(String id, String source, boolean inForce, String roles) {
        return new Candidate(id, "Bản " + id, source, 0.9, inForce, inForce ? null : "Bản mới hơn",
                inForce ? null : List.of("*"), List.of(roles));
    }

    private static Comparison result(String verdict, String target, Candidate... candidates) {
        Changes changes = target == null ? null
                : new Changes(target, "Bản " + target, true, null, List.of(), List.of(), List.of(), 1, 2, 0, 9);
        return new Comparison(verdict, target, target == null ? null : "Bản " + target,
                List.of("Nội dung giống 90% với “Bản " + target + "”."),
                java.util.Arrays.stream(candidates).map(Candidate::allowedRoles).toList(),
                List.of(), List.of(candidates), List.of(), changes, 76);
    }

    private void answers(Comparison result) {
        when(ai.compare(any(), any(), anyBoolean(), any())).thenReturn(result);
    }

    private static String code(org.junit.jupiter.api.function.Executable call) {
        return assertThrows(ApiException.class, call).getCode();
    }

    /** comparison.json is an answer of app/knowledge_graph/compare.py, not written by hand. */
    @Test
    void theAnswerOfTheAiServiceIsReadInFull() throws Exception {
        try (var answer = getClass().getResourceAsStream("/comparison.json")) {
            answers(JsonMapper.builder().build().readValue(answer, Comparison.class));
        }
        assertTrue(service.compare(document, version));

        VersionComparisonDto shown = service.get(version.getId());
        assertEquals(List.of("NEW_VERSION", "d25"), List.of(shown.verdict(), shown.targetId()));
        assertEquals("Quy chế mẫu 2025", shown.candidates().stream()
                .filter(item -> item.documentId().equals("d21")).findFirst().orElseThrow().replacedBy());
        assertEquals(1, shown.warnings().size());
        assertTrue(shown.changes().byArticle());
        assertEquals(List.of(1, 1, 0, 6), List.of(shown.changes().addedCount(), shown.changes().changedCount(),
                shown.changes().removedCount(), shown.changes().unchangedCount()));
        assertTrue(shown.changes().changed().get(0).get("after").toString().contains("7.000"));
    }

    // --------------------------------------------------------------- approval
    @Test
    void aDocumentOfItsOwnNeedsNoChoice() {
        answers(result("NEW", null));
        service.requireSettled(document, version);
        assertEquals("NEW", version.getComparisonVerdict());
        assertNull(version.getRelation());
    }

    @Test
    void approvalWaitsForAChoiceAndGoesOnOnceItIsMade() {
        answers(result("NEW_VERSION", OLD, candidate(OLD, "pdf", true, "*")));
        assertEquals("COMPARISON_CHOICE", code(() -> service.requireSettled(document, version)));

        VersionComparisonDto chosen = service.choose(version.getId(), "NEW_VERSION", OLD);

        assertEquals(List.of("NEW_VERSION", OLD, "Bản " + OLD, "Lê Văn Quản Lý"), List.of(chosen.relation(),
                chosen.relationTargetId(), chosen.relationTargetTitle(), chosen.relationBy()));
        assertFalse(chosen.needsChoice());
        service.requireSettled(document, version);
    }

    @Test
    void anUnreachableAiServiceDoesNotFailTheUploadButHoldsTheApproval() {
        when(ai.compare(any(), any(), anyBoolean(), any())).thenThrow(new RuntimeException("connection refused"));

        assertFalse(service.compare(document, version));
        assertEquals("COMPARISON_MISSING", code(() -> service.requireSettled(document, version)));
        assertTrue(service.get(version.getId()).needsChoice());

        service.choose(version.getId(), "NEW", null);
        service.requireSettled(document, version);
    }

    @Test
    void aResultFromBeforeAnotherApprovalIsMeasuredAgain() {
        answers(result("NEW", null));
        service.compare(document, version);
        when(versions.existsByReviewStatusAndReviewedAtAfter(eq(DocumentLabels.REVIEW_APPROVED), any())).thenReturn(true);
        answers(result("DUPLICATE", OLD, candidate(OLD, "upload", true, "*")));

        assertEquals("COMPARISON_CHOICE", code(() -> service.requireSettled(document, version)));
    }

    @Test
    void aChoiceWhoseTargetWasReplacedMeanwhileIsAskedAgain() {
        answers(result("NEW_VERSION", OLD, candidate(OLD, "upload", true, "*")));
        service.compare(document, version);
        service.choose(version.getId(), "NEW_VERSION", OLD);

        DocumentEntity faster = document("Bản của người khác", "*");
        DocumentVersionEntity theirs = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(faster.getId()).build();
        when(versions.findByRelationAndRelationTargetAndCurrentTrueAndReviewStatus("NEW_VERSION", OLD, "APPROVED"))
                .thenReturn(List.of(theirs));
        when(versions.existsByReviewStatusAndReviewedAtAfter(any(), any())).thenReturn(true);

        assertEquals("COMPARISON_CHOICE", code(() -> service.requireSettled(document, version)));
        assertNull(version.getRelation());
        assertEquals("RELATION_TARGET", code(() -> service.choose(version.getId(), "NEW_VERSION", OLD)));
    }

    @Test
    void theNextVersionOfAPublishedDocumentIsNotHeld() {
        DocumentVersionEntity published = DocumentVersionEntity.builder().id(UUID.randomUUID())
                .documentId(document.getId()).current(true).reviewStatus(DocumentLabels.REVIEW_APPROVED).build();
        when(versions.findByDocumentId(document.getId())).thenReturn(List.of(published, version));
        answers(result("NEW_VERSION", OLD, candidate(OLD, "upload", true, "*")));
        service.compare(document, version);

        service.requireSettled(document, version);
        VersionComparisonDto shown = service.get(version.getId());
        assertFalse(shown.needsChoice() || shown.mayChoose());
        verify(ai).compare(any(), any(), eq(true), any());
    }

    // ---------------------------------------------------------------- choices
    @Test
    void aDuplicateIsWithdrawnWithAReason() {
        answers(result("DUPLICATE", OLD, candidate(OLD, "upload", true, "*")));
        service.compare(document, version);

        service.choose(version.getId(), "DUPLICATE", OLD);

        assertEquals(DocumentLabels.REVIEW_REJECTED, version.getReviewStatus());
        assertTrue(version.getReviewNote().contains("Bản " + OLD));
    }

    @Test
    void onlyADocumentInForceFromTheListCanBeReplaced() {
        answers(result("UNSURE", OLD, candidate(OLD, "pdf", true, "*"), candidate("gone", "pdf", false, "*"),
                candidate("waiting", "pending", true, "*")));
        service.compare(document, version);

        assertEquals("RELATION_TARGET", code(() -> service.choose(version.getId(), "NEW_VERSION", "gone")));
        assertEquals("RELATION_TARGET", code(() -> service.choose(version.getId(), "NEW_VERSION", "waiting")));
        assertEquals("RELATION_TARGET", code(() -> service.choose(version.getId(), "AMENDS", "unknown")));
        assertEquals("RELATION_UNKNOWN", code(() -> service.choose(version.getId(), "GOP", OLD)));
        assertNull(version.getRelation());
    }

    @Test
    void onlyTheUploaderOrAnAdministratorDecidesAndOnlyWhilePending() {
        answers(result("UNSURE", OLD, candidate(OLD, "pdf", true, "*")));
        service.compare(document, version);

        as("MANAGER", UUID.randomUUID());
        assertFalse(service.get(version.getId()).mayChoose());
        assertEquals("FORBIDDEN", code(() -> service.choose(version.getId(), "NEW", null)));
        as("EMPLOYEE", UUID.randomUUID());
        assertEquals("NOT_FOUND", code(() -> service.get(version.getId())));

        as("ADMIN", UUID.randomUUID());
        service.choose(version.getId(), "NEW", null);
        version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
        assertEquals("VERSION_SETTLED", code(() -> service.choose(version.getId(), "NEW", null)));
    }

    // ------------------------------------------------------------- who sees what
    @Test
    void anUploaderWhoMayNotReadTheMatchLearnsOnlyThatThereIsOne() {
        answers(result("NEW_VERSION", OLD, candidate(OLD, "upload", true, "ADMIN")));
        service.compare(document, version);

        VersionComparisonDto shown = service.get(version.getId());

        assertTrue(shown.restricted() && shown.needsChoice() && !shown.mayChoose());
        assertFalse(JsonMapper.builder().build().writeValueAsString(shown).contains(OLD));
        assertNull(shown.changes());
        assertEquals("FORBIDDEN", code(() -> service.choose(version.getId(), "NEW", null)));

        as("ADMIN", UUID.randomUUID());
        assertEquals("Bản " + OLD, service.get(version.getId()).targetTitle());
        assertNotNull(service.get(version.getId()).changes());
    }

    @Test
    void theNewerEditionIsNamedOnTheOldDocumentUntilItIsRemoved() {
        DocumentEntity old = document("Quy chế chi tiêu 2025", "*");
        DocumentEntity newer = document("Quy chế chi tiêu 2026", "*");
        DocumentVersionEntity published = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(newer.getId()).build();
        when(versions.findByRelationAndRelationTargetAndCurrentTrueAndReviewStatus(
                "NEW_VERSION", old.getId().toString(), "APPROVED")).thenReturn(List.of(published));

        assertEquals(newer.getTitle(), service.replacement(old).title());
        newer.setAllowedRoles("ADMIN");
        assertNull(service.replacement(old).title());
        newer.setLifecycleStatus(DocumentLabels.RETIRED);
        assertNull(service.replacement(old));
    }

    @Test
    void versionsWaitingForReviewAreComparedToo() {
        DocumentEntity other = document("Quy chế của phòng khác", "*");
        DocumentVersionEntity waiting = pendingVersion(other);
        waiting.setCreatedAt(LocalDateTime.now());
        DocumentChunkEntity chunk = DocumentChunkEntity.builder().content("Điều 1.").sectionPath("Chương I > Điều 1").build();
        when(chunks.findByVersionIdOrderByChunkIndexAsc(waiting.getId())).thenReturn(List.of(chunk));
        when(versions.findByReviewStatusOrderByCreatedAtAsc(DocumentLabels.REVIEW_PENDING)).thenReturn(List.of(version, waiting));
        answers(result("NEW", null));

        service.compare(document, version);

        verify(ai).compare(any(), org.mockito.ArgumentMatchers.argThat(pending -> pending.size() == 1
                && pending.get(0).chunks().get(0).sectionPath().equals(List.of("Chương I", "Điều 1"))), eq(false), any());
        verify(documents, never()).save(any());
    }
}
