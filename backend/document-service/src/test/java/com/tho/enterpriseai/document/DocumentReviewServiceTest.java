package com.tho.enterpriseai.document;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.security.CurrentUser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class DocumentReviewServiceTest {

    private final DocumentRepository documents = mock(DocumentRepository.class);
    private final DocumentVersionRepository versions = mock(DocumentVersionRepository.class);
    private final IngestionTaskRepository tasks = mock(IngestionTaskRepository.class);
    private final IngestionService ingestion = mock(IngestionService.class);
    private final IngestionQueue queue = mock(IngestionQueue.class);
    private final AiIngestClient ai = mock(AiIngestClient.class);
    private final DocumentComparisonService comparisons = mock(DocumentComparisonService.class);
    private final EventPublisher events = mock(EventPublisher.class);
    private final CurrentUser user = mock(CurrentUser.class);
    private final DocumentReviewService service =
            new DocumentReviewService(documents, versions, tasks, ingestion, queue, ai, comparisons, events, user, false);

    private DocumentEntity document;
    private DocumentVersionEntity version;
    /** A manager uploaded the version; an administrator (Trần Thu Hà) reviews it. */
    private final UUID uploaderId = UUID.randomUUID();
    private final UUID reviewerId = UUID.randomUUID();

    @BeforeEach
    void setUp() {
        document = DocumentEntity.builder().id(UUID.randomUUID()).documentCode("NQ-01").title("Nội quy lao động")
                .allowedRoles("*").build();
        version = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(document.getId())
                .versionNumber(2).status("INGESTED").createdBy("Lê Văn Quản Lý").createdById(uploaderId).createdAt(LocalDateTime.now())
                .reviewStatus(DocumentLabels.REVIEW_PENDING).build();
        when(documents.findById(document.getId())).thenReturn(Optional.of(document));
        when(versions.findById(version.getId())).thenReturn(Optional.of(version));
        when(ingestion.newTaskId()).thenReturn("task-9");
        when(tasks.save(any())).thenAnswer(call -> call.getArgument(0));
        when(user.role()).thenReturn("ADMIN");
        when(user.fullName()).thenReturn("Trần Thu Hà");
        when(user.email()).thenReturn("admin@congty.vn");
        when(user.id()).thenReturn(reviewerId);
    }

    @Test
    void anotherReviewerApprovesAndTheVersionIsPublished() {
        service.approve(version.getId(), "Đã đối chiếu bản ký");

        assertEquals(DocumentLabels.REVIEW_APPROVED, version.getReviewStatus());
        assertEquals("Trần Thu Hà", version.getReviewedBy());
        verify(queue).submit(argThat(DocumentReviewServiceTest::isPublishTask));
        // the manager who uploaded it hears the outcome
        verify(events).publish(eq(Events.NOTIFICATION_REQUESTED), argThat(payload ->
                payload instanceof Events.NotificationRequested request && uploaderId.equals(request.userId())));
    }

    @Test
    void aManagerUploadsButNeverReviewsNotEvenSomeoneElsesVersion() {
        when(user.role()).thenReturn("MANAGER");
        when(user.id()).thenReturn(UUID.randomUUID());

        assertThrows(ResponseStatusException.class, () -> service.approve(version.getId(), null));
        assertThrows(ResponseStatusException.class, () -> service.reject(version.getId(), "Sai số hiệu"));
        assertThrows(ResponseStatusException.class, service::pending);
        verify(queue, never()).submit(any());
    }

    @Test
    void theSelfReviewCheckUsesTheAccountNotTheName() {
        // Another administrator who happens to share the uploader's name is not the uploader.
        when(user.fullName()).thenReturn("Lê Văn Quản Lý");

        service.approve(version.getId(), null);

        assertEquals(DocumentLabels.REVIEW_APPROVED, version.getReviewStatus());
    }

    @Test
    void withFourEyesTheUploaderCannotApproveTheirOwnVersion() {
        when(user.id()).thenReturn(uploaderId);

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.approve(version.getId(), null));

        assertEquals(HttpStatus.FORBIDDEN, error.getStatusCode());
        verify(queue, never()).submit(any());
    }

    @Test
    void selfReviewCanBeAllowedForAOnePersonInstallation() {
        DocumentReviewService solo =
                new DocumentReviewService(documents, versions, tasks, ingestion, queue, ai, comparisons, events, user, true);
        when(user.id()).thenReturn(uploaderId);

        solo.approve(version.getId(), null);

        verify(queue).submit(argThat(DocumentReviewServiceTest::isPublishTask));
        assertEquals("Tự duyệt (người tải lên).", version.getReviewNote());
    }

    @Test
    void aVersionThatResemblesAnotherDocumentWaitsForAChoice() {
        org.mockito.Mockito.doThrow(com.tho.enterpriseai.config.ApiException.conflict("COMPARISON_CHOICE", "Hãy chọn"))
                .when(comparisons).requireSettled(document, version);

        assertThrows(com.tho.enterpriseai.config.ApiException.class, () -> service.approve(version.getId(), null));

        assertEquals(DocumentLabels.REVIEW_PENDING, version.getReviewStatus());
        verify(queue, never()).submit(any());
    }

    @Test
    void anEmployeeCannotReview() {
        when(user.role()).thenReturn("EMPLOYEE");

        assertThrows(ResponseStatusException.class, () -> service.approve(version.getId(), null));
        assertThrows(ResponseStatusException.class, () -> service.reject(version.getId(), "x"));
    }

    @Test
    void rejectingNeedsAReasonAndNeverPublishes() {
        assertThrows(ResponseStatusException.class, () -> service.reject(version.getId(), "  "));

        service.reject(version.getId(), "Sai số hiệu văn bản");

        assertEquals(DocumentLabels.REVIEW_REJECTED, version.getReviewStatus());
        verify(queue, never()).submit(any());
        verify(events).publish(eq(Events.NOTIFICATION_REQUESTED), argThat(payload ->
                payload instanceof Events.NotificationRequested request
                        && uploaderId.equals(request.userId())
                        && request.body().contains("Sai số hiệu văn bản")));
    }

    @Test
    void onlyAPendingProcessedVersionCanBeReviewed() {
        version.setStatus("PROCESSING");
        assertThrows(ResponseStatusException.class, () -> service.approve(version.getId(), null));

        version.setStatus("INGESTED");
        version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
        assertThrows(ResponseStatusException.class, () -> service.approve(version.getId(), null));
    }

    @Test
    void retiringRemovesTheDocumentFromTheAiAndRestoringRepublishesIt() {
        when(user.role()).thenReturn("ADMIN");
        version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
        version.setCurrent(true);
        when(versions.findByDocumentIdAndCurrentTrue(document.getId())).thenReturn(Optional.of(version));

        service.retire(document.getId());
        assertEquals(DocumentLabels.RETIRED, document.getLifecycleStatus());
        verify(ai).deleteDocumentVectors(document.getId().toString());

        service.restore(document.getId());
        assertEquals(DocumentLabels.ACTIVE, document.getLifecycleStatus());
        verify(queue).submit(argThat(DocumentReviewServiceTest::isPublishTask));
    }

    @Test
    void newLabelsAreCheckedAndResentWithTheChunks() {
        when(user.role()).thenReturn("ADMIN");
        version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
        when(versions.findByDocumentIdAndCurrentTrue(document.getId())).thenReturn(Optional.of(version));

        assertThrows(ResponseStatusException.class,
                () -> service.updateLabels(document.getId(), "bat_buoc_lam", null, null, null, null));

        service.updateLabels(document.getId(), DocumentLabels.AUTHORITY_EXTERNAL, "cong_nghe_thong_tin",
                DocumentLabels.SENSITIVITY_CONFIDENTIAL, null, null);

        assertEquals(DocumentLabels.SENSITIVITY_CONFIDENTIAL, document.getSensitivity());
        verify(queue).submit(argThat(DocumentReviewServiceTest::isPublishTask));
    }

    @Test
    void administratorsAreNotifiedWhenAVersionWaits() {
        service.onVersionAwaitingReview(new IngestionService.VersionAwaitingReview(document.getId(), version.getId()));

        // workplace-service tells them; this service only asks, through an event.
        verify(events).publish(eq(Events.NOTIFICATION_REQUESTED), argThat(payload ->
                payload instanceof Events.NotificationRequested request
                        && request.userId() == null
                        && request.roles().equals(List.of("ADMIN"))
                        && request.href().equals("/documents/" + document.getId())));
    }

    @Test
    void thePendingQueueListsProcessedVersionsOfActiveDocuments() {
        when(versions.findByReviewStatusOrderByCreatedAtAsc(DocumentLabels.REVIEW_PENDING)).thenReturn(List.of(version));

        assertEquals(1, service.pending().size());
        document.setLifecycleStatus(DocumentLabels.RETIRED);
        assertEquals(0, service.pending().size());
    }

    private static boolean isPublishTask(IngestionTaskEntity task) {
        return "task-9".equals(task.getId()) && task.getKind() == IngestionTaskEntity.Kind.PUBLISH;
    }
}
