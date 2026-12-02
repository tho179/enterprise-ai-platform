package com.tho.enterpriseai.user;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.springframework.transaction.annotation.Transactional;

class UserChangePublishingImpl implements UserChangePublishing {

    @PersistenceContext
    private EntityManager entityManager;

    private final EventPublisher events;

    UserChangePublishingImpl(EventPublisher events) {
        this.events = events;
    }

    @Override
    @Transactional
    public <S extends User> S save(S user) {
        S saved;
        if (user.getId() == null) {
            entityManager.persist(user);
            saved = user;
        } else {
            saved = entityManager.merge(user);
        }
        events.publish(Events.USER_UPSERTED, UserEvents.upserted(saved));
        return saved;
    }
}
