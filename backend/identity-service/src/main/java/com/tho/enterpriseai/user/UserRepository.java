package com.tho.enterpriseai.user;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Saving goes through {@link UserChangePublishing}, which also announces the change. */
public interface UserRepository extends JpaRepository<User, UUID>, JpaSpecificationExecutor<User>, UserChangePublishing {

    /** Implemented by UserChangePublishingImpl: saves and announces user.upserted. */
    @Override
    <S extends User> S save(S user);

    Optional<User> findByEmail(String email);

    Optional<User> findByEmailIgnoreCase(String email);

    boolean existsByEmail(String email);

    List<User> findByRoleAndActiveTrueOrderByFullName(String role);

    List<User> findByDepartmentId(UUID departmentId);

    long countByRole(String role);

    long countByActiveTrue();

    record DepartmentSize(UUID departmentId, long members) {
    }

    @Query("select new com.tho.enterpriseai.user.UserRepository$DepartmentSize(u.department.id, count(u)) "
            + "from User u where u.department is not null group by u.department.id")
    List<DepartmentSize> countByDepartment();
}
