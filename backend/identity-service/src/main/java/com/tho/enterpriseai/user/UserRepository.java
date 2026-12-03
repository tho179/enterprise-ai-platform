package com.tho.enterpriseai.user;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** Saving goes through {@link UserChangePublishing}, which also announces the change. */
public interface UserRepository extends JpaRepository<User, UUID>, UserChangePublishing {

    /** Implemented by UserChangePublishingImpl: saves and announces user.upserted. */
    @Override
    <S extends User> S save(S user);
    Optional<User> findByEmail(String email);

    Optional<User> findByEmailIgnoreCase(String email);
    boolean existsByEmail(String email);
    List<User> findByRole(String role);
}
