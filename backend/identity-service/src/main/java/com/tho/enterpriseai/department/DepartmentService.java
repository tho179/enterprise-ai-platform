package com.tho.enterpriseai.department;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * The department catalogue. The other services know a department from the accounts
 * in it (user.upserted carries its id, name and head), so a new name or head is
 * announced by saving every account of the department again.
 */
@Service
public class DepartmentService {

    public record DepartmentRequest(
            @NotBlank(message = "Vui lòng nhập mã phòng ban.")
            @Pattern(regexp = "^[A-Za-z0-9-]{1,20}$", message = "Mã gồm 1–20 chữ cái không dấu, số hoặc dấu gạch ngang.")
            String code,
            @NotBlank(message = "Vui lòng nhập tên phòng ban.") @Size(max = 120) String name,
            @Size(max = 120) String field,
            UUID headId
    ) {
    }

    public record DepartmentResponse(UUID id, String code, String name, String field, UUID headId, String headName,
                                     long members) {
    }

    private final DepartmentRepository departments;
    private final UserRepository users;
    private final Clock clock;

    public DepartmentService(DepartmentRepository departments, UserRepository users, Clock clock) {
        this.departments = departments;
        this.users = users;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public List<DepartmentResponse> list() {
        List<Department> all = departments.findAllByOrderByName();
        Map<UUID, Long> members = users.countByDepartment().stream()
                .collect(Collectors.toMap(UserRepository.DepartmentSize::departmentId, UserRepository.DepartmentSize::members));
        Map<UUID, String> heads = users.findAllById(all.stream().map(Department::getHeadId).filter(Objects::nonNull).toList())
                .stream().collect(Collectors.toMap(User::getId, User::getFullName));
        return all.stream()
                .map(department -> toResponse(department, heads.get(department.getHeadId()),
                        members.getOrDefault(department.getId(), 0L)))
                .toList();
    }

    @Transactional
    public DepartmentResponse create(DepartmentRequest request) {
        Department department = new Department();
        department.setCreatedAt(LocalDateTime.now(clock));
        User head = fill(department, request);
        return toResponse(departments.save(department), head == null ? null : head.getFullName(), 0);
    }

    @Transactional
    public DepartmentResponse update(UUID id, DepartmentRequest request) {
        Department department = find(id);
        String name = department.getName();
        UUID headId = department.getHeadId();
        User head = fill(department, request);
        departments.save(department);
        List<User> members = users.findByDepartmentId(id);
        if (!name.equals(department.getName()) || !Objects.equals(headId, department.getHeadId())) {
            members.forEach(users::save);
        }
        return toResponse(department, head == null ? null : head.getFullName(), members.size());
    }

    @Transactional
    public void delete(UUID id) {
        Department department = find(id);
        if (!users.findByDepartmentId(id).isEmpty()) {
            throw ApiException.conflict("DEPARTMENT_IN_USE",
                    "Phòng ban còn nhân viên; hãy chuyển họ sang phòng khác trước khi xóa.");
        }
        departments.delete(department);
    }

    public Department find(UUID id) {
        return departments.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy phòng ban."));
    }

    /** Copies the request into the department and returns its head, if one is named. */
    private User fill(Department department, DepartmentRequest request) {
        String code = request.code().trim().toUpperCase(Locale.ROOT);
        String name = request.name().trim();
        departments.findByCodeIgnoreCase(code).filter(other -> !other.getId().equals(department.getId())).ifPresent(other -> {
            throw ApiException.conflict("DEPARTMENT_EXISTS", "Mã phòng ban đã được dùng.");
        });
        departments.findByNameIgnoreCase(name).filter(other -> !other.getId().equals(department.getId())).ifPresent(other -> {
            throw ApiException.conflict("DEPARTMENT_EXISTS", "Tên phòng ban đã được dùng.");
        });
        User head = null;
        if (request.headId() != null) {
            head = users.findById(request.headId())
                    .orElseThrow(() -> ApiException.notFound("Không tìm thấy người được chọn làm trưởng phòng."));
            if (!"MANAGER".equals(head.getRole()) || !head.isActive()) {
                throw ApiException.badRequest("HEAD_NOT_MANAGER",
                        "Trưởng phòng phải là tài khoản đang hoạt động có vai trò Quản lý.");
            }
        }
        department.setCode(code);
        department.setName(name);
        department.setField(request.field() == null || request.field().isBlank() ? null : request.field().trim());
        department.setHeadId(request.headId());
        return head;
    }

    private static DepartmentResponse toResponse(Department department, String headName, long members) {
        return new DepartmentResponse(department.getId(), department.getCode(), department.getName(),
                department.getField(), department.getHeadId(), headName, members);
    }
}
