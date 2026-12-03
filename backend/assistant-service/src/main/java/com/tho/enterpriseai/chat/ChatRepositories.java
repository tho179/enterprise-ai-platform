package com.tho.enterpriseai.chat;

import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

interface ChatSessionRepository extends JpaRepository<ChatSessionEntity, UUID> {

    List<ChatSessionEntity> findByUserEmailOrderByUpdatedAtDesc(String userEmail, Pageable pageable);

    Optional<ChatSessionEntity> findByIdAndUserEmail(UUID id, String userEmail);

    @Modifying
    @Query("delete from ChatSessionEntity s where s.updatedAt < :before")
    int deleteOlderThan(@Param("before") LocalDateTime before);

    @Modifying
    @Query("delete from ChatSessionEntity s where s.userEmail = :email")
    int deleteByUserEmail(@Param("email") String email);

    /** The owner's sign-in e-mail changed (user.email-changed): their conversations follow. */
    @Modifying
    @Query("update ChatSessionEntity s set s.userEmail = :to where lower(s.userEmail) = lower(:from)")
    int moveToEmail(@Param("from") String from, @Param("to") String to);
}

interface ChatMessageRepository extends JpaRepository<ChatMessageEntity, UUID> {

    List<ChatMessageEntity> findBySessionIdOrderByCreatedAtAsc(UUID sessionId);

    List<ChatMessageEntity> findBySessionIdOrderByCreatedAtDesc(UUID sessionId, Pageable pageable);

    long countBySessionId(UUID sessionId);

    List<ChatMessageEntity> findByCreatedAtAfter(LocalDateTime since);
}

interface ChatCitationRepository extends JpaRepository<ChatCitationEntity, UUID> {

    List<ChatCitationEntity> findByMessageIdInOrderByCitationIndexAsc(Collection<UUID> messageIds);
}

interface QaSuggestionRepository extends JpaRepository<QaSuggestionEntity, UUID> {

    Optional<QaSuggestionEntity> findByMessageId(UUID messageId);

    List<QaSuggestionEntity> findByStatusOrderByCreatedAtDesc(String status, Pageable pageable);
}
