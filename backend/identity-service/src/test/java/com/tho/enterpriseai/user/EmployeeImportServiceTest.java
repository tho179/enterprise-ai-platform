package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.department.Department;
import com.tho.enterpriseai.department.DepartmentRepository;
import org.dhatim.fastexcel.Workbook;
import org.dhatim.fastexcel.Worksheet;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.time.Clock;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class EmployeeImportServiceTest {

    private static final String[] HEADER =
            {"Họ và tên", "Email", "Vai trò", "Phòng ban", "Chức vụ", "Điện thoại", "Email quản lý"};

    private final UserRepository users = mock(UserRepository.class);
    private final DepartmentRepository departments = mock(DepartmentRepository.class);
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder(4);
    private final EmployeeImportService service = new EmployeeImportService(users, departments,
            new EmailPolicy("congty.vn"), encoder, new TransactionTemplate(mock(PlatformTransactionManager.class)),
            Clock.systemDefaultZone());
    private final List<User> saved = new ArrayList<>();

    @BeforeEach
    void setUp() {
        when(departments.findAll()).thenReturn(List.of(
                Department.builder().id(UUID.randomUUID()).code("CNTT").name("Phòng Công nghệ thông tin").build()));
        when(users.save(any())).thenAnswer(call -> {
            User user = call.getArgument(0);
            if (user.getId() == null) {
                user.setId(UUID.randomUUID());
                saved.add(user);
            }
            return user;
        });
    }

    private static MockMultipartFile excel(Object[]... rows) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        try (Workbook workbook = new Workbook(out, "test", "1.0")) {
            Worksheet sheet = workbook.newWorksheet("Nhân viên");
            for (int row = 0; row < rows.length; row++) {
                for (int column = 0; column < rows[row].length; column++) {
                    if (rows[row][column] instanceof Number number) sheet.value(row, column, number);
                    else if (rows[row][column] != null) sheet.value(row, column, (String) rows[row][column]);
                }
            }
        } catch (IOException exception) {
            throw new IllegalStateException(exception);
        }
        return new MockMultipartFile("file", "nhan-vien.xlsx", null, out.toByteArray());
    }

    @Test
    void createsTheAccountsWithTheirDepartmentAndAManagerFromTheSameFile() {
        EmployeeImportService.Result result = service.run(excel(HEADER,
                new Object[]{"Nguyễn Văn An", "AN@congty.vn", "Nhân viên", "cntt", "Lập trình viên", 912345678, "ha@congty.vn"},
                new Object[]{"Trần Thu Hà", "ha@congty.vn", "Quản lý", "Phòng Công nghệ thông tin"}), true);

        assertTrue(result.committed());
        User an = saved.get(0);
        User ha = saved.get(1);
        assertEquals("an@congty.vn", an.getEmail());
        assertEquals("EMPLOYEE", an.getRole());
        assertEquals("Phòng Công nghệ thông tin", an.departmentName());
        assertEquals("0912345678", an.getPhone());          // Excel dropped the first zero
        assertEquals(ha.getId(), an.getManagerId());
        assertTrue(an.isMustChangePassword());
        assertTrue(encoder.matches(result.rows().get(0).temporaryPassword(), an.getPassword()));
    }

    @Test
    void withoutCommitNothingIsCreatedAndNoPasswordIsShown() {
        EmployeeImportService.Result result = service.run(excel(HEADER,
                new Object[]{"Nguyễn Văn An", "an@congty.vn"}), false);

        assertFalse(result.committed());
        assertEquals(0, result.invalid());
        assertNull(result.rows().get(0).temporaryPassword());
        verify(users, never()).save(any());
    }

    @Test
    void oneWrongRowStopsTheWholeFileAndEveryMistakeIsNamed() {
        when(users.existsByEmail("co@congty.vn")).thenReturn(true);
        when(users.findByEmailIgnoreCase(any())).thenReturn(Optional.empty());

        EmployeeImportService.Result result = service.run(excel(HEADER,
                new Object[]{"Nguyễn Văn An", "an@congty.vn"},
                new Object[]{"Lê B", "co@congty.vn", "Quản trị viên", "Phòng Lạ", null, null, "ai@congty.vn"},
                new Object[]{"Lê Văn C", "an@congty.vn"},
                new Object[]{"Lê Văn D", "d@gmail.com"}), true);

        assertFalse(result.committed());
        assertEquals(3, result.invalid());
        assertEquals(List.of("Vai trò phải là Nhân viên, Quản lý hoặc Hỗ trợ IT."),
                result.rows().get(1).errors().stream().filter(error -> error.startsWith("Vai trò")).toList());
        assertEquals(4, result.rows().get(1).errors().size());   // e-mail in use, role, department, manager
        assertEquals(List.of("Email bị lặp trong tệp."), result.rows().get(2).errors());
        assertEquals(3, result.rows().get(1).row());             // the row number shown in Excel
        verify(users, never()).save(any());
    }

    @Test
    void managersWhoReportToEachOtherAreRefused() {
        EmployeeImportService.Result result = service.run(excel(HEADER,
                new Object[]{"Trần Thu Hà", "ha@congty.vn", "MANAGER", null, null, null, "long@congty.vn"},
                new Object[]{"Phạm Đức Long", "long@congty.vn", "MANAGER", null, null, null, "ha@congty.vn"}), true);
        assertEquals(2, result.invalid());
        assertEquals(List.of("Quan hệ quản lý bị vòng lặp."), result.rows().get(0).errors());
    }

    @Test
    void aFileThatIsNotExcelOrHasNoHeaderIsRefused() {
        assertEquals("IMPORT_FORMAT", assertThrows(ApiException.class, () -> service.run(
                new MockMultipartFile("file", "a.xlsx", null, "not a zip".getBytes()), false)).getCode());
        assertEquals("IMPORT_HEADER", assertThrows(ApiException.class, () -> service.run(
                excel(new Object[]{"Nguyễn Văn An", "an@congty.vn"}), false)).getCode());
    }
}
