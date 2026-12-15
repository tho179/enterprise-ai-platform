package com.tho.enterpriseai.user;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** The account copy (user_directory); written only by UserDirectorySync. */
public interface UserRepository extends JpaRepository<User, UUID>, JpaSpecificationExecutor<User> {

    Optional<User> findByEmail(String email);

    List<User> findByRole(String role);

    boolean existsByDepartmentIdAndDepartmentHeadId(UUID departmentId, UUID departmentHeadId);
}
