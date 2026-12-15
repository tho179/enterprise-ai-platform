package com.tho.enterpriseai.document;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface DocumentVersionRepository extends JpaRepository<DocumentVersionEntity, UUID> {

    List<DocumentVersionEntity> findByDocumentIdOrderByVersionNumberDesc(UUID documentId);

    Optional<DocumentVersionEntity> findByDocumentIdAndCurrentTrue(UUID documentId);

    Optional<DocumentVersionEntity> findFirstByDocumentIdOrderByVersionNumberDesc(UUID documentId);

    List<DocumentVersionEntity> findByDocumentId(UUID documentId);

    List<DocumentVersionEntity> findByReviewStatusOrderByCreatedAtAsc(String reviewStatus);

    List<DocumentVersionEntity> findByFileHash(String fileHash);

    /** Whether a version was published after this moment: a comparison made before it is out of date. */
    boolean existsByReviewStatusAndReviewedAtAfter(String reviewStatus, LocalDateTime moment);

    /** Published versions that a person declared to be the new edition of this document. */
    List<DocumentVersionEntity> findByRelationAndRelationTargetAndCurrentTrueAndReviewStatus(
            String relation, String relationTarget, String reviewStatus);

    @Transactional
    void deleteByDocumentId(UUID documentId);
}
