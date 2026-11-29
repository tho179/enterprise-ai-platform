package com.tho.enterpriseai.document;

import com.tho.enterpriseai.document.dto.DocumentListDto;
import com.tho.enterpriseai.document.dto.UploadTicketDto;
import com.tho.enterpriseai.security.CurrentUser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.InOrder;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** Business rules of DocumentService: input checks, read permission, versions, delete order. */
class DocumentServiceTest {

    private static final byte[] PDF = "%PDF-1.4\n%fake but valid header\n".getBytes(StandardCharsets.US_ASCII);

    private final DocumentRepository documents = mock(DocumentRepository.class);
    private final DocumentVersionRepository versions = mock(DocumentVersionRepository.class);
    private final DocumentChunkRepository chunks = mock(DocumentChunkRepository.class);
    private final IngestionTaskRepository tasks = mock(IngestionTaskRepository.class);
    private final IngestionService ingestion = mock(IngestionService.class);
    private final IngestionQueue queue = mock(IngestionQueue.class);
    private final AiIngestClient aiIngest = mock(AiIngestClient.class);
    private final CurrentUser user = mock(CurrentUser.class);
    private final PdfProcessor pdf = mock(PdfProcessor.class);

    @TempDir
    Path uploads;

    private DocumentService service;

    @BeforeEach
    void setUp() {
        service = new DocumentService(documents, versions, chunks, tasks, ingestion, queue, aiIngest, user, pdf,
                uploads.toString(), true);
        when(user.role()).thenReturn("ADMIN");
        when(user.fullName()).thenReturn("Quản trị viên");
        when(ingestion.newTaskId()).thenReturn("task-1");
        when(documents.save(any())).thenAnswer(call -> {
            DocumentEntity entity = call.getArgument(0);
            if (entity.getId() == null) entity.setId(UUID.randomUUID());
            return entity;
        });
        when(versions.save(any())).thenAnswer(call -> {
            DocumentVersionEntity entity = call.getArgument(0);
            if (entity.getId() == null) entity.setId(UUID.randomUUID());
            return entity;
        });
        when(tasks.save(any())).thenAnswer(call -> call.getArgument(0));
    }

    private static MockMultipartFile file(String name, byte[] content) {
        return new MockMultipartFile("file", name, "application/pdf", content);
    }

    private static DocumentEntity document(String roles) {
        return DocumentEntity.builder().id(UUID.randomUUID()).documentCode("D-" + roles.hashCode())
                .title("Tài liệu " + roles).category("Quy chế").allowedRoles(roles).build();
    }

    private static DocumentVersionEntity version(UUID documentId, String status, boolean current) {
        return DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(documentId).versionNumber(1)
                .status(status).current(current).storagePath("/nonexistent.pdf")
                .reviewStatus(DocumentLabels.REVIEW_APPROVED).build();
    }

    private static HttpStatus statusOf(ResponseStatusException error) {
        return HttpStatus.valueOf(error.getStatusCode().value());
    }

    // ------------------------------------------------------------------ upload
    @Test
    void uploadSavesDocumentThenVersionThenStartsIngestion() throws Exception {
        UploadTicketDto ticket = service.upload("ql-01", "Quy chế", "Quy chế", "EMPLOYEE, manager",
                file("quy-che.pdf", PDF));

        InOrder order = inOrder(documents, versions, tasks, queue);
        order.verify(documents).save(any());
        order.verify(versions).save(any());
        order.verify(tasks).save(any());
        order.verify(queue).submit(argThat(task -> "task-1".equals(task.getId())
                && task.getKind() == IngestionTaskEntity.Kind.PROCESS));
        assertEquals("task-1", ticket.taskId());
        try (var stored = Files.list(uploads)) {
            assertEquals(1, stored.count(), "the PDF is kept for re-indexing");
        }
    }

    @Test
    void uploadRejectsAFileThatIsNotAPdfAndKeepsNothing() throws Exception {
        ResponseStatusException error = assertThrows(ResponseStatusException.class, () ->
                service.upload("QL-02", "Tiêu đề", "Quy chế", "*", file("anh.pdf", "GIF89a....".getBytes())));

        assertEquals(HttpStatus.BAD_REQUEST, statusOf(error));
        verify(documents, never()).save(any());
        try (var stored = Files.list(uploads)) {
            assertEquals(0, stored.count(), "the rejected file is deleted");
        }
    }

    @Test
    void uploadKeepsTheOriginalFormatOfWordAndMarkdownFiles() throws Exception {
        byte[] docx = {'P', 'K', 3, 4, 20, 0, 6, 0};
        service.upload("IT-01", "Hướng dẫn VPN", "IT", "*", file("vpn.DOCX", docx));
        service.upload("IT-02", "Onboarding", "IT", "*",
                file("onboarding.md", "# Onboarding\nBật MFA.".getBytes(StandardCharsets.UTF_8)));

        try (var stored = Files.list(uploads)) {
            assertEquals(List.of("docx", "md"), stored
                    .map(path -> path.getFileName().toString().replaceAll(".*\\.", ""))
                    .sorted().toList());
        }
    }

    @Test
    void uploadRejectsRenamedBinariesAndUnknownFormats() throws Exception {
        ResponseStatusException renamed = assertThrows(ResponseStatusException.class, () ->
                service.upload("IT-03", "T", "C", "*", file("virus.docx", "MZ\0\0".getBytes())));
        assertEquals(HttpStatus.BAD_REQUEST, statusOf(renamed));
        ResponseStatusException binaryText = assertThrows(ResponseStatusException.class, () ->
                service.upload("IT-04", "T", "C", "*", file("note.txt", new byte[]{'a', 0, 'b'})));
        assertEquals(HttpStatus.BAD_REQUEST, statusOf(binaryText));
        ResponseStatusException executable = assertThrows(ResponseStatusException.class, () ->
                service.upload("IT-05", "T", "C", "*", file("setup.exe", PDF)));
        assertEquals(HttpStatus.BAD_REQUEST, statusOf(executable));

        verify(documents, never()).save(any());
        try (var stored = Files.list(uploads)) {
            assertEquals(0, stored.count());
        }
    }

    @Test
    void highlightedPreviewIsOnlyForPdf() {
        DocumentEntity doc = document("*");
        DocumentVersionEntity docx = version(doc.getId(), "INGESTED", true);
        docx.setStoragePath("/data/uploads/vpn.docx");
        DocumentChunkEntity chunk = DocumentChunkEntity.builder().chunkId("c0").versionId(docx.getId()).build();
        when(documents.findById(doc.getId())).thenReturn(Optional.of(doc));
        when(versions.findByDocumentIdAndCurrentTrue(doc.getId())).thenReturn(Optional.of(docx));
        when(chunks.findByVersionIdAndChunkId(docx.getId(), "c0")).thenReturn(Optional.of(chunk));

        ResponseStatusException image = assertThrows(ResponseStatusException.class,
                () -> service.renderChunkPreview(doc.getId(), "c0"));
        ResponseStatusException highlighted = assertThrows(ResponseStatusException.class,
                () -> service.renderChunkPdf(doc.getId(), "c0"));
        assertEquals(HttpStatus.UNSUPPORTED_MEDIA_TYPE, statusOf(image));
        assertEquals(HttpStatus.UNSUPPORTED_MEDIA_TYPE, statusOf(highlighted));
    }

    @Test
    void uploadRejectsUnknownRolesAndDuplicateCodes() {
        ResponseStatusException roles = assertThrows(ResponseStatusException.class, () ->
                service.upload("QL-03", "T", "C", "EMPLOYEE,DIRECTOR", file("a.pdf", PDF)));
        assertEquals(HttpStatus.BAD_REQUEST, statusOf(roles));

        when(documents.existsByDocumentCodeIgnoreCase("QL-04")).thenReturn(true);
        ResponseStatusException duplicate = assertThrows(ResponseStatusException.class, () ->
                service.upload("ql-04", "T", "C", "*", file("a.pdf", PDF)));
        assertEquals(HttpStatus.CONFLICT, statusOf(duplicate));
        verify(documents, never()).save(any());
    }

    @Test
    void newVersionIsRefusedWhileThePreviousOneIsStillProcessing() {
        DocumentEntity doc = document("*");
        when(documents.findById(doc.getId())).thenReturn(Optional.of(doc));
        when(versions.findByDocumentId(doc.getId())).thenReturn(List.of(version(doc.getId(), "PROCESSING", true)));

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.uploadVersion(doc.getId(), file("v2.pdf", PDF)));

        assertEquals(HttpStatus.CONFLICT, statusOf(error));
        verify(queue, never()).submit(any());
    }

    // ------------------------------------------------------------ read access
    @Test
    void employeeListsOnlyDocumentsOpenToTheirRole() {
        DocumentEntity open = document("*");
        DocumentEntity employees = document("EMPLOYEE,MANAGER");
        DocumentEntity managers = document("MANAGER");
        when(documents.findByFilters(any(), any(), any())).thenReturn(List.of(open, employees, managers));
        for (DocumentEntity doc : List.of(open, employees, managers)) {
            when(versions.findByDocumentIdAndCurrentTrue(doc.getId()))
                    .thenReturn(Optional.of(version(doc.getId(), "INGESTED", true)));
        }

        when(user.role()).thenReturn("EMPLOYEE");
        DocumentListDto employeeView = service.list(null, null, null);
        when(user.role()).thenReturn("ADMIN");
        DocumentListDto adminView = service.list(null, null, null);

        assertEquals(2, employeeView.total());
        assertEquals(3, adminView.total());
    }

    @Test
    void aDocumentWaitingForReviewIsHiddenFromEmployeesButNotFromReviewers() {
        DocumentEntity published = document("*");
        DocumentEntity waiting = document("*");
        when(documents.findByFilters(any(), any(), any())).thenReturn(List.of(published, waiting));
        when(versions.findByDocumentIdAndCurrentTrue(published.getId()))
                .thenReturn(Optional.of(version(published.getId(), "INGESTED", true)));
        DocumentVersionEntity pending = version(waiting.getId(), "INGESTED", true);
        pending.setReviewStatus(DocumentLabels.REVIEW_PENDING);
        when(versions.findByDocumentIdAndCurrentTrue(waiting.getId())).thenReturn(Optional.of(pending));
        when(documents.findById(waiting.getId())).thenReturn(Optional.of(waiting));

        when(user.role()).thenReturn("EMPLOYEE");
        assertEquals(1, service.list(null, null, null).total());
        ResponseStatusException error = assertThrows(ResponseStatusException.class, () -> service.get(waiting.getId()));
        assertEquals(HttpStatus.NOT_FOUND, statusOf(error));

        for (String reviewer : List.of("MANAGER", "ADMIN")) {
            when(user.role()).thenReturn(reviewer);
            assertEquals(2, service.list(null, null, null).total());
        }
    }

    @Test
    void aDocumentTheUserMayNotReadLooksLikeItDoesNotExist() {
        DocumentEntity managers = document("MANAGER");
        when(documents.findById(managers.getId())).thenReturn(Optional.of(managers));
        when(user.role()).thenReturn("EMPLOYEE");

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.get(managers.getId()));

        assertEquals(HttpStatus.NOT_FOUND, statusOf(error));
    }

    // ------------------------------------------------------- current version
    @Test
    void onlyAnIngestedVersionCanBecomeCurrent() {
        DocumentVersionEntity failed = version(UUID.randomUUID(), "FAILED", false);
        when(versions.findById(failed.getId())).thenReturn(Optional.of(failed));

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.setCurrent(failed.getId()));

        assertEquals(HttpStatus.CONFLICT, statusOf(error));
    }

    @Test
    void anOlderVersionIsReindexedBeforeTheFlagsChange() {
        DocumentEntity doc = document("*");
        DocumentVersionEntity old = version(doc.getId(), "INGESTED", false);
        DocumentVersionEntity current = version(doc.getId(), "INGESTED", true);
        when(versions.findById(old.getId())).thenReturn(Optional.of(old));
        when(documents.findById(doc.getId())).thenReturn(Optional.of(doc));
        when(versions.findByDocumentId(doc.getId())).thenReturn(List.of(old, current));
        when(chunks.findByVersionIdOrderByChunkIndexAsc(old.getId()))
                .thenReturn(List.of(DocumentChunkEntity.builder().chunkId("c1").build()));

        service.setCurrent(old.getId());

        InOrder order = inOrder(aiIngest, versions, ingestion);
        order.verify(aiIngest).ingest(any(), any(), any());
        order.verify(versions, org.mockito.Mockito.atLeastOnce()).save(any());
        order.verify(ingestion).dropSupersededVectors(doc.getId(), old.getId());
        assertTrue(old.isCurrent());
        assertEquals(false, current.isCurrent());
    }

    @Test
    void ifReindexingFailsTheCurrentVersionDoesNotChange() {
        DocumentEntity doc = document("*");
        DocumentVersionEntity old = version(doc.getId(), "INGESTED", false);
        DocumentVersionEntity current = version(doc.getId(), "INGESTED", true);
        when(versions.findById(old.getId())).thenReturn(Optional.of(old));
        when(documents.findById(doc.getId())).thenReturn(Optional.of(doc));
        when(chunks.findByVersionIdOrderByChunkIndexAsc(old.getId()))
                .thenReturn(List.of(DocumentChunkEntity.builder().chunkId("c1").build()));
        doThrow(new RuntimeException("ai-service down")).when(aiIngest).ingest(any(), any(), any());

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.setCurrent(old.getId()));

        assertEquals(HttpStatus.BAD_GATEWAY, statusOf(error));
        assertTrue(current.isCurrent());
        assertEquals(false, old.isCurrent());
        verify(versions, never()).save(any());
    }

    // ------------------------------------------------------------------ delete
    @Test
    void deleteRemovesVectorsFirstThenRowsChildrenBeforeParent() {
        DocumentEntity doc = document("*");
        when(documents.findAllById(List.of(doc.getId()))).thenReturn(List.of(doc));
        when(versions.findByDocumentId(doc.getId())).thenReturn(List.of(version(doc.getId(), "INGESTED", true)));

        assertEquals(1, service.delete(List.of(doc.getId())));

        InOrder order = inOrder(aiIngest, tasks, chunks, versions, documents);
        order.verify(aiIngest).deleteDocumentVectors(doc.getId().toString());
        order.verify(tasks).deleteByDocumentId(doc.getId());
        order.verify(chunks).deleteByDocumentId(doc.getId());
        order.verify(versions).deleteByDocumentId(doc.getId());
        order.verify(documents).delete(doc);
    }

    @Test
    void ifVectorsCannotBeDeletedNoRowIsDeleted() {
        DocumentEntity doc = document("*");
        when(documents.findAllById(List.of(doc.getId()))).thenReturn(List.of(doc));
        when(versions.findByDocumentId(doc.getId())).thenReturn(List.of(version(doc.getId(), "INGESTED", true)));
        doThrow(new RuntimeException("qdrant down")).when(aiIngest).deleteDocumentVectors(anyString());

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.delete(List.of(doc.getId())));

        assertEquals(HttpStatus.BAD_GATEWAY, statusOf(error));
        verify(documents, never()).delete(any());
        verify(chunks, never()).deleteByDocumentId(any());
    }

    @Test
    void aDocumentBeingIngestedCannotBeDeleted() {
        DocumentEntity doc = document("*");
        when(documents.findAllById(List.of(doc.getId()))).thenReturn(List.of(doc));
        when(versions.findByDocumentId(doc.getId())).thenReturn(List.of(version(doc.getId(), "PROCESSING", true)));

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.delete(List.of(doc.getId())));

        assertEquals(HttpStatus.CONFLICT, statusOf(error));
        verify(aiIngest, never()).deleteDocumentVectors(anyString());
    }

    @Test
    void aVersionWaitingForReviewCannotBeMadeCurrent() {
        DocumentEntity doc = document("*");
        DocumentVersionEntity pending = version(doc.getId(), "INGESTED", false);
        pending.setReviewStatus(DocumentLabels.REVIEW_PENDING);
        when(versions.findById(pending.getId())).thenReturn(Optional.of(pending));
        when(documents.findById(doc.getId())).thenReturn(Optional.of(doc));

        ResponseStatusException error = assertThrows(ResponseStatusException.class,
                () -> service.setCurrent(pending.getId()));

        assertEquals(HttpStatus.CONFLICT, statusOf(error));
        verify(aiIngest, never()).ingest(any(), any(), any());
    }
}
