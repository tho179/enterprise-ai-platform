package com.tho.enterpriseai.document;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.InOrder;

import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** The asynchronous 5-step pipeline: fallback to PDFBox, failure states, re-indexing. */
class IngestionServiceTest {

    private final DocumentRepository documents = mock(DocumentRepository.class);
    private final DocumentVersionRepository versions = mock(DocumentVersionRepository.class);
    private final DocumentChunkRepository chunks = mock(DocumentChunkRepository.class);
    private final IngestionTaskRepository tasks = mock(IngestionTaskRepository.class);
    private final PdfProcessor pdf = mock(PdfProcessor.class);
    private final AiParseClient parser = mock(AiParseClient.class);
    private final AiIngestClient indexer = mock(AiIngestClient.class);
    private final DocumentComparisonService comparisons = mock(DocumentComparisonService.class);
    private final org.springframework.context.ApplicationEventPublisher events =
            mock(org.springframework.context.ApplicationEventPublisher.class);
    private final IngestionService service =
            new IngestionService(documents, versions, chunks, tasks, pdf, parser, indexer, comparisons, events);

    private DocumentEntity document;
    private DocumentVersionEntity version;
    private IngestionTaskEntity task;

    @BeforeEach
    void setUp() {
        document = DocumentEntity.builder().id(UUID.randomUUID()).documentCode("QC-01").title("Quy chế")
                .allowedRoles("*").build();
        version = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(document.getId())
                .versionNumber(1).status("PROCESSING").current(true).storagePath("/data/uploads/a.pdf")
                .reviewStatus(DocumentLabels.REVIEW_APPROVED).build();
        task = IngestionTaskEntity.builder().id("task-1").documentId(document.getId()).versionId(version.getId())
                .status("PROCESSING").step(1).build();
        when(tasks.findById("task-1")).thenReturn(Optional.of(task));
        when(documents.findById(document.getId())).thenReturn(Optional.of(document));
        when(versions.findById(version.getId())).thenReturn(Optional.of(version));
        when(versions.findByDocumentId(document.getId())).thenReturn(List.of(version));
    }

    private static PdfProcessor.PdfContent twoPages() {
        return new PdfProcessor.PdfContent(2, List.of(
                new PdfProcessor.ExtractedChunk(0, 1, "Điều 1. Phạm vi điều chỉnh", List.of()),
                new PdfProcessor.ExtractedChunk(1, 2, "Điều 2. Đối tượng áp dụng", List.of())));
    }

    @Test
    void whenAiExtractionFailsPdfBoxTakesOverAndTheVersionIsIngested() {
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());

        service.process("task-1", false);

        verify(chunks).saveAll(anyList());
        verify(indexer).ingest(any(), any(), anyList());
        assertEquals("INGESTED", version.getStatus());
        assertEquals(2, version.getChunkCount());
        assertEquals("INGESTED", task.getStatus());
        assertEquals(5, task.getStep());
    }

    @Test
    void whenBothExtractorsFailTheVersionAndTaskAreMarkedFailed() {
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenThrow(new RuntimeException("encrypted PDF"));

        service.process("task-1", false);

        assertEquals("FAILED", version.getStatus());
        assertEquals("FAILED", task.getStatus());
        assertTrue(task.getMessage().contains("ai-service down"));
        verify(indexer, never()).ingest(any(), any(), anyList());
    }

    @Test
    void aWordFileThatTheAiServiceCannotReadFailsWithoutTryingPdfBox() {
        version.setStoragePath("/data/uploads/a.docx");
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service: corrupt docx"));

        service.process("task-1", false);

        verify(pdf, never()).extract(any(Path.class));
        assertEquals("FAILED", version.getStatus());
        assertTrue(task.getMessage().contains("corrupt docx"));
    }

    @Test
    void whenTheVectorStoreRejectsTheChunksTheVersionIsNotIngested() {
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());
        doThrow(new RuntimeException("qdrant down")).when(indexer).ingest(any(), any(), anyList());

        service.process("task-1", false);

        assertEquals("FAILED", version.getStatus());
        assertEquals("FAILED", task.getStatus());
    }

    @Test
    void reindexingReplacesOldChunksAndVectorsBeforeWritingNewOnes() {
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());

        service.process("task-1", true);

        InOrder order = inOrder(chunks, indexer);
        order.verify(chunks).deleteByVersionId(version.getId());
        order.verify(indexer).deleteVersionVectors(document.getId(), version.getId());
        order.verify(chunks).saveAll(anyList());
        order.verify(indexer).ingest(any(), any(), anyList());
    }

    @Test
    void runningATaskAgainReplacesChunksLeftByAnInterruptedRun() {
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());

        service.process("task-1", false);

        InOrder order = inOrder(chunks);
        order.verify(chunks).deleteByVersionId(version.getId());
        order.verify(chunks).saveAll(anyList());
        // A new upload has no vectors yet; only a re-index drops them.
        verify(indexer, never()).deleteVersionVectors(document.getId(), version.getId());
    }

    @Test
    void aNewVersionBecomesCurrentAndOldVectorsAreDropped() {
        DocumentVersionEntity old = DocumentVersionEntity.builder().id(UUID.randomUUID())
                .documentId(document.getId()).versionNumber(0).status("INGESTED").current(true).build();
        version.setCurrent(false);
        when(versions.findByDocumentId(document.getId())).thenReturn(List.of(old, version));
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());

        service.process("task-1", false);

        assertTrue(version.isCurrent());
        assertEquals(false, old.isCurrent());
        verify(indexer).deleteVersionVectors(document.getId(), old.getId());
    }

    // ------------------------------------------------------------ review gate

    @Test
    void aVersionWaitingForReviewIsChunkedButNotSentToTheAi() {
        version.setReviewStatus(DocumentLabels.REVIEW_PENDING);
        when(parser.parse(any(Path.class))).thenThrow(new RuntimeException("ai-service down"));
        when(pdf.extract(any(Path.class))).thenReturn(twoPages());

        service.process("task-1", false);

        verify(chunks).saveAll(anyList());
        verify(indexer, never()).ingest(any(), any(), anyList());
        verify(events).publishEvent(new IngestionService.VersionAwaitingReview(document.getId(), version.getId()));
        assertEquals("INGESTED", version.getStatus());
        assertTrue(task.getMessage().contains("chờ duyệt"));
    }

    @Test
    void publishingSendsTheStoredChunksAndMakesTheVersionCurrent() {
        DocumentChunkEntity chunk = DocumentChunkEntity.builder().chunkId("c1").content("Điều 1").build();
        when(chunks.findByVersionIdOrderByChunkIndexAsc(version.getId())).thenReturn(List.of(chunk));
        version.setCurrent(false);

        service.publish("task-1");

        verify(indexer).ingest(document, version, List.of(chunk));
        verify(pdf, never()).extract(any(Path.class));
        assertTrue(version.isCurrent());
        assertEquals("INGESTED", task.getStatus());
    }

    @Test
    void anUnapprovedVersionIsNeverPublished() {
        version.setReviewStatus(DocumentLabels.REVIEW_REJECTED);

        service.publish("task-1");

        verify(indexer, never()).ingest(any(), any(), anyList());
        assertEquals("FAILED", task.getStatus());
    }

    @Test
    void aRetiredDocumentIsNeverPublished() {
        document.setLifecycleStatus(DocumentLabels.RETIRED);

        service.publish("task-1");

        verify(indexer, never()).ingest(any(), any(), anyList());
    }

    @Test
    void rebuildingHighlightsFillsOnlyThePassagesThatHaveNone() {
        DocumentChunkEntity done = DocumentChunkEntity.builder().chunkId("c0").pageStart(1)
                .content("Điều 1. Phạm vi").highlightJson("[{\"x\":0.1,\"y\":0.1,\"w\":0.5,\"h\":0.02}]").build();
        DocumentChunkEntity found = DocumentChunkEntity.builder().chunkId("c1").pageStart(2)
                .content("Điều 2. Đối tượng").build();
        DocumentChunkEntity lost = DocumentChunkEntity.builder().chunkId("c2").pageStart(3)
                .content("Điều 3. Giải thích từ ngữ").build();
        when(chunks.findByVersionIdOrderByChunkIndexAsc(version.getId())).thenReturn(List.of(done, found, lost));
        AiParseClient.ParseResponse.Word word = new AiParseClient.ParseResponse.Word("Điều", 0.1, 0.2, 0.05, 0.02);
        when(parser.parse(any(Path.class))).thenReturn(new AiParseClient.ParseResponse(true, 3, 3, 0, List.of(
                new AiParseClient.ParseResponse.Page(2, "Điều 2. Đối tượng", "native", List.of(word)),
                new AiParseClient.ParseResponse.Page(3, "Điều 3. Giải thích từ ngữ", "native", List.of(word))),
                List.of()));
        when(pdf.locateInPages(any(), org.mockito.ArgumentMatchers.anyInt(), org.mockito.ArgumentMatchers.anyInt(),
                any(String.class))).thenAnswer(call -> {
            java.util.Map<Integer, List<PdfProcessor.Rect>> words = call.getArgument(0);
            int pageStart = call.getArgument(1);
            assertEquals(1, words.get(pageStart).size(), "Bộ dò nhận đúng các từ của trang");
            // c1's words are on the page after the one recorded for it.
            return pageStart == 2
                    ? new PdfProcessor.Located(3, List.of(new PdfProcessor.Rect(0.1, 0.2, 0.6, 0.02, "Điều 2. Đối tượng")))
                    : new PdfProcessor.Located(pageStart, List.of());
        });

        IngestionService.HighlightRebuild result = service.rebuildHighlights(version);

        assertEquals(new IngestionService.HighlightRebuild(version.getId(), 3, 2, 1), result);
        assertEquals("[{\"x\":0.10000,\"y\":0.20000,\"w\":0.60000,\"h\":0.02000,\"p\":3}]", found.getHighlightJson());
        assertEquals(3, DocumentService.highlightPage(found), "Mở trang có đoạn, không phải trang ghi nhận");
        assertEquals(1, DocumentService.highlightPage(done));
        assertEquals(null, lost.getHighlightJson());
        assertTrue(done.getHighlightJson().startsWith("[{\"x\":0.1,"), "Đoạn đã có tô vàng giữ nguyên");
        verify(chunks).saveAll(List.of(found, lost));
        verify(indexer, never()).ingest(any(), any(), anyList());
    }

    @Test
    void rebuildingHighlightsDoesNotReadTheFileWhenNothingIsMissing() {
        DocumentChunkEntity done = DocumentChunkEntity.builder().chunkId("c0").pageStart(1)
                .content("Điều 1").highlightJson("[{\"x\":0.1,\"y\":0.1,\"w\":0.5,\"h\":0.02}]").build();
        when(chunks.findByVersionIdOrderByChunkIndexAsc(version.getId())).thenReturn(List.of(done));

        assertEquals(new IngestionService.HighlightRebuild(version.getId(), 1, 0, 0), service.rebuildHighlights(version));
        verify(parser, never()).parse(any(Path.class));
    }
}
