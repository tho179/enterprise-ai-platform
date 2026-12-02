package com.tho.enterpriseai.user;

/**
 * Replaces {@code UserRepository.save}: every saved account is also announced as
 * {@code user.upserted}, in the same transaction (outbox), so the other services'
 * copies of the account follow every change, wherever it is made (ADR 0015).
 */
public interface UserChangePublishing {

    <S extends User> S save(S user);
}
