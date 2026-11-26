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
    private final IngestionService service =
            new IngestionService(documents, versions, chunks, tasks, pdf, parser, indexer);

    private DocumentEntity document;
    private DocumentVersionEntity version;
    private IngestionTaskEntity task;

    @BeforeEach
    void setUp() {
        document = DocumentEntity.builder().id(UUID.randomUUID()).documentCode("QC-01").title("Quy chế")
                .allowedRoles("*").build();
        version = DocumentVersionEntity.builder().id(UUID.randomUUID()).documentId(document.getId())
                .versionNumber(1).status("PROCESSING").current(true).storagePath("/data/uploads/a.pdf").build();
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
}
