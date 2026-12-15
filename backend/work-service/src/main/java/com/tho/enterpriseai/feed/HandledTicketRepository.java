package com.tho.enterpriseai.feed;

import org.springframework.data.domain.Limit;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface HandledTicketRepository extends JpaRepository<HandledTicket, UUID> {

    List<HandledTicket> findByAssigneeIdOrderByCreatedAtDesc(UUID assigneeId, Limit limit);
}
