package com.tho.enterpriseai.approval;

import com.tho.enterpriseai.user.User;
import org.springframework.stereotype.Service;

import java.time.Clock;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/** Writes and reads the decision history of leave requests and IT tickets. */
@Service
public class ApprovalLog {

    public record Entry(String decision, String actorName, String actorRole, String comment, LocalDateTime createdAt) {
    }

    private final ApprovalRepository repository;
    private final Clock clock;

    public ApprovalLog(ApprovalRepository repository, Clock clock) {
        this.repository = repository;
        this.clock = clock;
    }

    public void record(String requestType, UUID requestId, User actor, String decision, String comment) {
        repository.save(ApprovalEntity.builder()
                .requestType(requestType)
                .requestId(requestId)
                .actor(actor)
                .decision(decision)
                .comment(comment == null || comment.isBlank() ? null : truncate(comment.trim()))
                .createdAt(LocalDateTime.now(clock))
                .build());
    }

    public List<Entry> history(String requestType, UUID requestId) {
        return repository.findByRequestTypeAndRequestIdOrderByCreatedAtAsc(requestType, requestId).stream()
                .map(row -> new Entry(row.getDecision(), row.getActor().getFullName(), row.getActor().getRole(),
                        row.getComment(), row.getCreatedAt()))
                .toList();
    }

    private static String truncate(String text) {
        return text.length() > 2000 ? text.substring(0, 2000) : text;
    }
}
