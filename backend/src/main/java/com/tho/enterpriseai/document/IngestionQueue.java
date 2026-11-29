package com.tho.enterpriseai.document;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executor;
import java.util.concurrent.RejectedExecutionException;

/**
 * Runs ingestion tasks on the worker pool, with the ingestion_tasks table as the
 * durable queue: a task stays PROCESSING until a worker finishes it.
 *
 * <p>The worker pool's own queue lives in memory, so a restart, or a full pool,
 * can leave a task PROCESSING that no worker holds. {@link #sweep()} hands such
 * tasks to a worker again, at startup and then every minute. A single backend
 * instance is assumed (one machine, see docs/engineering/architecture.md).
 */
@Component
public class IngestionQueue {

    private static final Logger logger = LoggerFactory.getLogger(IngestionQueue.class);
    static final String PROCESSING = "PROCESSING";

    private final IngestionService ingestionService;
    private final IngestionTaskRepository taskRepository;
    private final DocumentVersionRepository versionRepository;
    private final Executor executor;
    /** Tasks waiting in the worker pool or running in it. */
    private final Set<String> held = ConcurrentHashMap.newKeySet();

    public IngestionQueue(
            IngestionService ingestionService,
            IngestionTaskRepository taskRepository,
            DocumentVersionRepository versionRepository,
            @Qualifier("ingestionExecutor") Executor executor
    ) {
        this.ingestionService = ingestionService;
        this.taskRepository = taskRepository;
        this.versionRepository = versionRepository;
        this.executor = executor;
    }

    /**
     * Hand a saved task to a worker. When every worker is busy and the pool's
     * queue is full, the task stays PROCESSING and the next sweep submits it.
     */
    public void submit(IngestionTaskEntity task) {
        String taskId = task.getId();
        IngestionTaskEntity.Kind kind = task.getKind();
        if (!held.add(taskId)) {
            return;
        }
        try {
            executor.execute(() -> run(taskId, kind));
        } catch (RejectedExecutionException full) {
            held.remove(taskId);
            logger.info("Ingestion workers are busy; task {} waits for the next sweep", taskId);
        }
    }

    /** Submit every PROCESSING task that no worker holds. */
    @EventListener(ApplicationReadyEvent.class)
    @Scheduled(
            initialDelayString = "${app.ingestion.sweep-interval-ms:60000}",
            fixedDelayString = "${app.ingestion.sweep-interval-ms:60000}")
    public void sweep() {
        List<IngestionTaskEntity> waiting = taskRepository.findByStatusOrderByUpdatedAtDesc(PROCESSING);
        Set<UUID> versionsSeen = new HashSet<>();
        for (IngestionTaskEntity task : waiting) {
            if (held.contains(task.getId())) {
                versionsSeen.add(task.getVersionId());
                continue;
            }
            // Newest first: an older task for the same version was superseded.
            if (!versionsSeen.add(task.getVersionId()) || !versionIsProcessing(task)) {
                abandon(task);
                continue;
            }
            logger.info("Resuming {} task {} for version {}", task.getKind(), task.getId(), task.getVersionId());
            submit(task);
        }
    }

    boolean holds(String taskId) {
        return held.contains(taskId);
    }

    private void run(String taskId, IngestionTaskEntity.Kind kind) {
        try {
            switch (kind) {
                case PROCESS -> ingestionService.process(taskId, false);
                case REINDEX -> ingestionService.process(taskId, true);
                case PUBLISH -> ingestionService.publish(taskId);
            }
        } catch (RuntimeException exception) {
            // IngestionService records its own failures; this only guards the worker.
            logger.error("Ingestion task {} stopped unexpectedly", taskId, exception);
        } finally {
            held.remove(taskId);
        }
    }

    private boolean versionIsProcessing(IngestionTaskEntity task) {
        return versionRepository.findById(task.getVersionId())
                .map(version -> PROCESSING.equals(version.getStatus()))
                .orElse(false);
    }

    /** The version moved on without this task; close it so it is not resumed again. */
    private void abandon(IngestionTaskEntity task) {
        task.setStatus("FAILED");
        task.setMessage("Tác vụ bị gián đoạn và đã được thay bằng tác vụ khác của cùng phiên bản.");
        task.setUpdatedAt(LocalDateTime.now());
        taskRepository.save(task);
        logger.info("Closed superseded ingestion task {} for version {}", task.getId(), task.getVersionId());
    }
}
