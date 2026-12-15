package com.tho.enterpriseai;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.department.DepartmentService;
import com.tho.enterpriseai.department.DepartmentService.DepartmentRequest;
import com.tho.enterpriseai.department.DepartmentService.DepartmentResponse;
import com.tho.enterpriseai.user.UserService;
import com.tho.enterpriseai.user.dto.CreateUserRequest;
import com.tho.enterpriseai.user.dto.UserResponse;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.domain.PageRequest;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The queries and the V4 migration on a real PostgreSQL (SERVICE_DB_TESTS=true, see ServiceStartsTest). */
@SpringBootTest
@Transactional
@EnabledIfEnvironmentVariable(named = "SERVICE_DB_TESTS", matches = "true")
class AccountsDatabaseTest {

    @Autowired
    private UserService users;
    @Autowired
    private DepartmentService departments;

    @Test
    void theCatalogueStartsWithTheFormerChoicesAndTheSearchFiltersInTheDatabase() {
        assertTrue(departments.list().stream().map(DepartmentResponse::code).toList()
                .containsAll(List.of("BGD", "HCNS", "TCKT", "KD", "MKT", "CNTT")));

        DepartmentResponse lab = departments.create(new DepartmentRequest("LAB", "Phòng Thử nghiệm", null, null));
        for (int number = 1; number <= 3; number++) {
            create("Người Thử " + number, lab.id());
        }
        create("Người Ngoài Phòng", null);

        PageResponse<UserResponse> page = users.search("thử nghiệm", "EMPLOYEE", lab.id(), true, PageRequest.of(0, 2));
        assertEquals(3, page.totalElements());
        assertEquals(2, page.content().size());
        assertEquals("Phòng Thử nghiệm", page.content().get(0).getDepartment());
        assertEquals(0, users.search(null, null, lab.id(), false, PageRequest.of(0, 2)).totalElements());
        assertEquals(3, departments.list().stream().filter(row -> row.id().equals(lab.id())).findFirst().orElseThrow().members());
        assertTrue(users.counts().total() >= 4);
    }

    private void create(String name, UUID departmentId) {
        CreateUserRequest request = new CreateUserRequest();
        request.setFullName(name);
        request.setEmail(UUID.randomUUID() + "@congty.vn");
        request.setPassword("Tam12345");
        request.setRole("EMPLOYEE");
        request.setDepartmentId(departmentId);
        users.createUser(request);
    }
}
