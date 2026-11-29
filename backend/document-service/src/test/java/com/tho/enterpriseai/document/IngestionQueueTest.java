package com.tho.enterpriseai.document;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.Executor;
import java.util.concurrent.RejectedExecutionException;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** The ingestion_tasks table as a durable queue: restarts and a full worker pool lose no task. */
class IngestionQueueTest {

    private final IngestionService ingestion = mock(IngestionService.class);
    private final IngestionTaskRepository tasks = mock(IngestionTaskRepository.class);
    private final DocumentVersionRepository versions = mock(DocumentVersionRepository.class);
    /** Holds submitted work so a test decides when a worker runs it. */
    private final List<Runnable> pool = new ArrayList<>();
    private boolean poolFull;
    private final Executor executor = command -> {
        if (poolFull) {
            throw new RejectedExecutionException("full");
        }
        pool.add(command);
    };
    private final IngestionQueue queue = new IngestionQueue(ingestion, tasks, versions, executor);

    private DocumentVersionEntity version;

    @BeforeEach
    void setUp() {
        version = DocumentVersionEntity.builder().id(UUID.randomUUID()).status("PROCESSING").build();
        when(versions.findById(version.getId())).thenReturn(Optional.of(version));
        when(tasks.save(any())).thenAnswer(call -> call.getArgument(0));
    }

    @Test
    void eachKindRunsItsJob() {
        queue.submit(task("t-process", IngestionTaskEntity.Kind.PROCESS, 0));
        queue.submit(task("t-reindex", IngestionTaskEntity.Kind.REINDEX, 0));
        queue.submit(task("t-publish", IngestionTaskEntity.Kind.PUBLISH, 0));
        pool.forEach(Runnable::run);

        verify(ingestion).process("t-process", false);
        verify(ingestion).process("t-reindex", true);
        verify(ingestion).publish("t-publish");
    }

    @Test
    void aTaskLeftProcessingByARestartIsResumed() {
        when(tasks.findByStatusOrderByUpdatedAtDesc("PROCESSING"))
                .thenReturn(List.of(task("t-1", IngestionTaskEntity.Kind.PUBLISH, 0)));

        queue.sweep();
        pool.forEach(Runnable::run);

        verify(ingestion).publish("t-1");
        assertFalse(queue.holds("t-1"));
    }

    @Test
    void aTaskTheWorkersHoldIsNotSubmittedTwice() {
        IngestionTaskEntity task = task("t-1", IngestionTaskEntity.Kind.PROCESS, 0);
        when(tasks.findByStatusOrderByUpdatedAtDesc("PROCESSING")).thenReturn(List.of(task));

        queue.submit(task);
        queue.sweep();

        assertEquals(1, pool.size());
        assertTrue(queue.holds("t-1"));
    }

    @Test
    void whenTheWorkersAreFullTheTaskWaitsForTheNextSweep() {
        IngestionTaskEntity task = task("t-1", IngestionTaskEntity.Kind.PROCESS, 0);
        poolFull = true;

        queue.submit(task);

        assertFalse(queue.holds("t-1"));
        assertEquals("PROCESSING", task.getStatus());
        verify(tasks, never()).save(any());

        poolFull = false;
        when(tasks.findByStatusOrderByUpdatedAtDesc("PROCESSING")).thenReturn(List.of(task));
        queue.sweep();
        pool.forEach(Runnable::run);

        verify(ingestion).process("t-1", false);
    }

    @Test
    void onlyTheNewestTaskOfAVersionIsResumed() {
        IngestionTaskEntity newer = task("t-new", IngestionTaskEntity.Kind.REINDEX, 0);
        IngestionTaskEntity older = task("t-old", IngestionTaskEntity.Kind.PROCESS, 5);
        when(tasks.findByStatusOrderByUpdatedAtDesc("PROCESSING")).thenReturn(List.of(newer, older));

        queue.sweep();
        pool.forEach(Runnable::run);

        verify(ingestion).process("t-new", true);
        verify(ingestion, never()).process("t-old", false);
        assertEquals("FAILED", older.getStatus());
    }

    @Test
    void aTaskWhoseVersionMovedOnIsClosedNotRerun() {
        version.setStatus("INGESTED");
        IngestionTaskEntity task = task("t-1", IngestionTaskEntity.Kind.PROCESS, 0);
        when(tasks.findByStatusOrderByUpdatedAtDesc("PROCESSING")).thenReturn(List.of(task));

        queue.sweep();

        assertTrue(pool.isEmpty());
        assertEquals("FAILED", task.getStatus());
        verify(ingestion, never()).process(any(), anyBoolean());
    }

    @Test
    void aWorkerThatThrowsReleasesTheTask() {
        doThrow(new IllegalStateException("db down")).when(ingestion).publish("t-1");
        queue.submit(task("t-1", IngestionTaskEntity.Kind.PUBLISH, 0));

        pool.forEach(Runnable::run);

        assertFalse(queue.holds("t-1"));
        verify(ingestion, times(1)).publish("t-1");
    }

    private IngestionTaskEntity task(String id, IngestionTaskEntity.Kind kind, int minutesAgo) {
        return IngestionTaskEntity.builder()
                .id(id)
                .documentId(UUID.randomUUID())
                .versionId(version.getId())
                .kind(kind)
                .status("PROCESSING")
                .updatedAt(LocalDateTime.now().minusMinutes(minutesAgo))
                .build();
    }
}
