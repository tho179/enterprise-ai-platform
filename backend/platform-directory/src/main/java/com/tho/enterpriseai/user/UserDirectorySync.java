package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.MessagingConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.annotation.Bean;
import org.springframework.stereotype.Component;
import org.springframework.context.event.EventListener;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.HttpClientErrorException;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Keeps the account copy (user_directory) in step with identity-service:
 * <ul>
 *   <li>each {@code user.upserted} event writes the account as it now is;</li>
 *   <li>at startup the whole list is loaded, so changes made while this service
 *       was down are not missed;</li>
 *   <li>an e-mail not in the copy yet is fetched on demand ({@link #fetch}).</li>
 * </ul>
 * Every write is the full current state, so applying one twice or late is harmless.
 */
@Component
public class UserDirectorySync {

    /** Each service has its own queue, so each gets every event: e.g. {@code work.user-directory}. */
    private static final String QUEUE = "${app.user-directory-queue}";
    private static final Logger logger = LoggerFactory.getLogger(UserDirectorySync.class);
    private static final ParameterizedTypeReference<List<Events.UserUpserted>> USERS = new ParameterizedTypeReference<>() {
    };

    private final UserRepository users;
    private final InboxGuard inbox;
    private final RestClient identity;

    public UserDirectorySync(
            UserRepository users,
            InboxGuard inbox,
            ServiceClients clients,
            @Value("${app.identity-service-url:http://127.0.0.1:8081}") String identityUrl
    ) {
        this.users = users;
        this.inbox = inbox;
        this.identity = clients.to(identityUrl, Duration.ofSeconds(3), Duration.ofSeconds(10));
    }

    @Bean
    public Declarables userDirectoryQueue(@Value(QUEUE) String queue) {
        return MessagingConfig.consumerQueue(queue, Events.USER_UPSERTED);
    }

    @RabbitListener(queues = QUEUE)
    @Transactional
    public void onUserUpserted(Message message) {
        EventEnvelope envelope = inbox.read(message);
        apply(inbox.payload(envelope, Events.UserUpserted.class));
    }

    @EventListener(ApplicationReadyEvent.class)
    public void loadAll() {
        try {
            List<Events.UserUpserted> all = identity.get().uri("/internal/users").retrieve().body(USERS);
            if (all != null) {
                Map<UUID, User> known = users.findAll().stream()
                        .collect(Collectors.toMap(User::getId, Function.identity()));
                users.saveAll(all.stream()
                        .map(account -> copy(account, known.getOrDefault(account.id(), new User()))).toList());
                logger.info("Account copy loaded from identity-service: {} account(s)", all.size());
            }
        } catch (RestClientException unreachable) {
            // Events still arrive; the copy catches up as accounts change.
            logger.warn("identity-service unreachable at startup, account copy not reloaded: {}", unreachable.getMessage());
        }
    }

    /** One account by e-mail, straight from identity-service, saved into the copy. */
    public Optional<User> fetch(String email) {
        try {
            Events.UserUpserted account = identity.get()
                    .uri(builder -> builder.path("/internal/users/by-email").queryParam("email", email).build())
                    .retrieve()
                    .body(Events.UserUpserted.class);
            return Optional.ofNullable(account).map(this::apply);
        } catch (HttpClientErrorException.NotFound missing) {
            return Optional.empty();
        } catch (RestClientException unreachable) {
            logger.warn("identity-service unreachable, account {} not fetched: {}", email, unreachable.getMessage());
            return Optional.empty();
        }
    }

    User apply(Events.UserUpserted account) {
        return users.save(copy(account, users.findById(account.id()).orElseGet(User::new)));
    }

    private static User copy(Events.UserUpserted account, User user) {
        user.setId(account.id());
        user.setFullName(account.fullName());
        user.setEmail(account.email());
        user.setRole(account.role());
        user.setActive(account.active());
        user.setManagerId(account.managerId());
        user.setPosition(account.position());
        user.setDepartment(account.department());
        user.setPhone(account.phone());
        user.setMustChangePassword(account.mustChangePassword());
        user.setPasswordChangedAt(account.passwordChangedAt());
        user.setCreatedAt(account.createdAt());
        user.setUpdatedAt(account.updatedAt());
        user.setDepartmentId(account.departmentId());
        user.setDepartmentHeadId(account.departmentHeadId());
        return user;
    }
}
