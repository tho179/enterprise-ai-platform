package com.tho.enterpriseai.user;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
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
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class UserManagerTest {

    private final UserRepository repository = mock(UserRepository.class);
    private final EventPublisher events = mock(EventPublisher.class);
    private final UserService service = new UserService(repository, mock(PasswordEncoder.class), events, new EmailPolicy("congty.vn"),
            mock(com.tho.enterpriseai.department.DepartmentService.class));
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

    @Test
    void theEmployeeAndBothManagersHearOfAChange() {
        User employee = add("nva", "EMPLOYEE");
        User before = add("ha", "MANAGER");
        User after = add("thu", "MANAGER");
        employee.setManagerId(before.getId());

        service.setManager(employee.getId(), after.getId());

        for (User told : new User[] {employee, before, after}) {
            verify(events).publish(eq(Events.NOTIFICATION_REQUESTED),
                    argThat(payload -> payload instanceof Events.NotificationRequested request
                            && told.getId().equals(request.userId())));
        }
    }

    @Test
    void choosingTheSameManagerAgainSendsNothing() {
        User employee = add("nva", "EMPLOYEE");
        User manager = add("ha", "MANAGER");
        employee.setManagerId(manager.getId());

        service.setManager(employee.getId(), manager.getId());

        verify(events, never()).publish(any(), any());
    }

    @Test
    void withoutAManagerTheEmployeeIsToldTheAdministratorsDecide() {
        User employee = add("nva", "EMPLOYEE");
        User manager = add("ha", "MANAGER");
        employee.setManagerId(manager.getId());

        service.setManager(employee.getId(), null);

        verify(events, times(2)).publish(eq(Events.NOTIFICATION_REQUESTED), any());
        verify(events).publish(eq(Events.NOTIFICATION_REQUESTED),
                argThat(payload -> payload instanceof Events.NotificationRequested request
                        && employee.getId().equals(request.userId())
                        && request.body().contains("quản trị viên")));
    }

    @Test
    void anAccountOutsideTheCompanyDomainIsRefused() {
        com.tho.enterpriseai.user.dto.CreateUserRequest request = new com.tho.enterpriseai.user.dto.CreateUserRequest();
        request.setFullName("Hoàng Lê Đức");
        request.setEmail("duchl224@congty.com");
        request.setPassword("Matkhau123");
        request.setRole("EMPLOYEE");

        ResponseStatusException error = assertThrows(ResponseStatusException.class, () -> service.createUser(request));

        assertEquals(org.springframework.http.HttpStatus.BAD_REQUEST, error.getStatusCode());
        org.junit.jupiter.api.Assertions.assertTrue(error.getReason().contains("@congty.vn"));
    }

    @Test
    void theEmailChangesEndsSessionsAndTellsTheOtherServices() {
        User user = add("duchl224", "EMPLOYEE");
        user.setEmail("duchl224@congty.com");
        when(repository.findByEmailIgnoreCase(any())).thenReturn(Optional.empty());

        UserResponse response = service.updateEmail(user.getId(), " DucHL224@congty.vn ");

        assertEquals("duchl224@congty.vn", response.getEmail());
        org.junit.jupiter.api.Assertions.assertNotNull(user.getPasswordChangedAt());
        verify(events).publish(eq(Events.USER_EMAIL_CHANGED), argThat(payload ->
                payload instanceof Events.UserEmailChanged change && change.userId().equals(user.getId())
                        && change.oldEmail().equals("duchl224@congty.com") && change.newEmail().equals("duchl224@congty.vn")));
    }

    @Test
    void anEmailOutsideTheDomainOrInUseIsRefused() {
        User user = add("duchl224", "EMPLOYEE");
        User other = add("nva", "EMPLOYEE");
        when(repository.findByEmailIgnoreCase("nva@congty.vn")).thenReturn(Optional.of(other));

        assertEquals(org.springframework.http.HttpStatus.BAD_REQUEST, assertThrows(ResponseStatusException.class,
                () -> service.updateEmail(user.getId(), "duc@gmail.com")).getStatusCode());
        assertEquals(org.springframework.http.HttpStatus.CONFLICT, assertThrows(ResponseStatusException.class,
                () -> service.updateEmail(user.getId(), "nva@congty.vn")).getStatusCode());
        verify(events, never()).publish(eq(Events.USER_EMAIL_CHANGED), any());
    }
}
