package com.tho.enterpriseai.reset;

import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

public interface PasswordResetRequestRepository extends JpaRepository<PasswordResetRequestEntity, UUID> {

    long countByUserIdAndRequestedAtAfter(UUID userId, LocalDateTime since);

    List<PasswordResetRequestEntity> findByStatusOrderByRequestedAtAsc(String status);

    List<PasswordResetRequestEntity> findByUserIdAndStatus(UUID userId, String status);
}
