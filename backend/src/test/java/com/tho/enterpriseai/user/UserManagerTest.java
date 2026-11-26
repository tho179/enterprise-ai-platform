package com.tho.enterpriseai.user;

import com.tho.enterpriseai.user.dto.UserResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.server.ResponseStatusException;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class UserManagerTest {

    private final UserRepository repository = mock(UserRepository.class);
    private final UserService service = new UserService(repository, mock(PasswordEncoder.class));
    private final Map<UUID, User> users = new HashMap<>();

    private User add(String name, String role) {
        User user = User.builder().id(UUID.randomUUID()).fullName(name).email(name + "@congty.vn").role(role).active(true).build();
        users.put(user.getId(), user);
        return user;
    }

    @BeforeEach
    void setUp() {
        when(repository.findById(any())).thenAnswer(call -> Optional.ofNullable(users.get(call.<UUID>getArgument(0))));
        when(repository.save(any())).thenAnswer(call -> call.getArgument(0));
    }

    @Test
    void aManagerIsAssignedAndShownByName() {
        User employee = add("nva", "EMPLOYEE");
        User manager = add("ha", "MANAGER");

        UserResponse response = service.setManager(employee.getId(), manager.getId());

        assertEquals(manager.getId(), response.getManagerId());
        assertEquals("ha", response.getManagerName());
        assertNull(service.setManager(employee.getId(), null).getManagerId());
    }

    @Test
    void onlyManagersCanManageAndNobodyManagesThemselves() {
        User employee = add("nva", "EMPLOYEE");
        User colleague = add("lhb", "EMPLOYEE");
        User manager = add("ha", "MANAGER");
        assertThrows(ResponseStatusException.class, () -> service.setManager(employee.getId(), colleague.getId()));
        assertThrows(ResponseStatusException.class, () -> service.setManager(manager.getId(), manager.getId()));
    }

    @Test
    void aLoopInTheChainIsRefused() {
        User director = add("director", "MANAGER");
        User head = add("head", "MANAGER");
        service.setManager(head.getId(), director.getId());   // director manages head
        assertThrows(ResponseStatusException.class, () -> service.setManager(director.getId(), head.getId()));
    }
}
