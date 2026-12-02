package com.tho.enterpriseai.approval;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface ApprovalRepository extends JpaRepository<ApprovalEntity, UUID> {

    List<ApprovalEntity> findByRequestTypeAndRequestIdOrderByCreatedAtAsc(String requestType, UUID requestId);

    List<ApprovalEntity> findByRequestType(String requestType);
}
