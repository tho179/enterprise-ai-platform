package com.tho.enterpriseai.messaging;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

public interface OutboxRepository extends JpaRepository<OutboxEvent, UUID> {

    List<OutboxEvent> findTop100ByPublishedAtIsNullOrderByCreatedAtAsc();

    /** Sent events are kept a while for tracing, then removed. */
    @Modifying
    @Transactional
    @Query("delete from OutboxEvent e where e.publishedAt < :before")
    int deletePublishedBefore(LocalDateTime before);
}
