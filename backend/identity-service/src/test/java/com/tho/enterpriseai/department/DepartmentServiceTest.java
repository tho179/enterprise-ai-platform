package com.tho.enterpriseai.department;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.department.DepartmentService.DepartmentRequest;
import com.tho.enterpriseai.department.DepartmentService.DepartmentResponse;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class DepartmentServiceTest {

    private final DepartmentRepository departments = mock(DepartmentRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final DepartmentService service = new DepartmentService(departments, users, Clock.systemDefaultZone());
    private final Department sales = Department.builder().id(UUID.randomUUID()).code("KD").name("Phòng Kinh doanh").build();
    private final User head = User.builder().id(UUID.randomUUID()).fullName("Trần Thu Hà").role("MANAGER").active(true).build();
    private final User member = User.builder().id(UUID.randomUUID()).fullName("Nguyễn Văn A").role("EMPLOYEE")
            .active(true).department(sales).build();

    @BeforeEach
    void setUp() {
        when(departments.save(any())).thenAnswer(call -> call.getArgument(0));
        when(departments.findById(sales.getId())).thenReturn(Optional.of(sales));
        when(users.findById(head.getId())).thenReturn(Optional.of(head));
        when(users.findById(member.getId())).thenReturn(Optional.of(member));
        when(users.findByDepartmentId(sales.getId())).thenReturn(List.of(member));
    }

    @Test
    void aNewHeadIsAnnouncedWithEveryMember() {
        DepartmentResponse updated = service.update(sales.getId(),
                new DepartmentRequest("kd", "Phòng Kinh doanh", "Kinh doanh", head.getId()));
        assertEquals("KD", updated.code());
        assertEquals("Trần Thu Hà", updated.headName());
        verify(users).save(member);                 // user.upserted carries the department's head
    }

    @Test
    void aChangeOthersDoNotSeeIsNotAnnounced() {
        service.update(sales.getId(), new DepartmentRequest("KD", "Phòng Kinh doanh", "Bán hàng", null));
        verify(users, never()).save(any());
    }

    @Test
    void onlyAManagerLeadsADepartment() {
        assertEquals("HEAD_NOT_MANAGER", assertThrows(ApiException.class, () -> service.update(sales.getId(),
                new DepartmentRequest("KD", "Phòng Kinh doanh", null, member.getId()))).getCode());
    }

    @Test
    void codesAndNamesAreUniqueAndADepartmentWithPeopleStays() {
        when(departments.findByCodeIgnoreCase("KD")).thenReturn(Optional.of(sales));
        assertEquals("DEPARTMENT_EXISTS", assertThrows(ApiException.class,
                () -> service.create(new DepartmentRequest("kd", "Phòng khác", null, null))).getCode());
        assertEquals("DEPARTMENT_IN_USE",
                assertThrows(ApiException.class, () -> service.delete(sales.getId())).getCode());
    }
}
