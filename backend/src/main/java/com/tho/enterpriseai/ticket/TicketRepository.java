package com.tho.enterpriseai.ticket;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.UUID;

public interface TicketRepository extends JpaRepository<TicketEntity, UUID> {

    List<TicketEntity> findAllByOrderByCreatedAtDesc();

    List<TicketEntity> findByRequesterIdOrderByCreatedAtDesc(UUID requesterId);

    /** Next number for IT-<year>-<number>; a sequence never hands the same number out twice. */
    @Query(value = "select nextval('it_ticket_number_seq')", nativeQuery = true)
    long nextNumber();
}
