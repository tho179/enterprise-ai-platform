package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.department.Department;
import com.tho.enterpriseai.department.DepartmentService;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.user.dto.CreateUserRequest;
import com.tho.enterpriseai.user.dto.ResetPasswordResponse;
import com.tho.enterpriseai.user.dto.UpdateUserRequest;
import com.tho.enterpriseai.user.dto.UserResponse;
import jakarta.persistence.criteria.JoinType;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
public class UserService {

    static final Set<String> ROLES = Set.of("EMPLOYEE", "MANAGER", "ADMIN", "IT_SUPPORT");

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final EventPublisher events;
    private final EmailPolicy emailPolicy;
    private final DepartmentService departments;

    public UserService(UserRepository userRepository, PasswordEncoder passwordEncoder, EventPublisher events,
                       EmailPolicy emailPolicy, DepartmentService departments) {
        this.departments = departments;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.events = events;
        this.emailPolicy = emailPolicy;
    }

    /** Accounts matching every given filter; a blank or null filter does not narrow. */
    @Transactional(readOnly = true)
    public PageResponse<UserResponse> search(String q, String role, UUID departmentId, Boolean active, Pageable pageable) {
        String needle = q == null || q.isBlank() ? null : "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
        Page<User> page = userRepository.findAll((user, query, builder) -> {
            List<Predicate> wanted = new ArrayList<>();
            if (needle != null) {
                wanted.add(builder.or(
                        builder.like(builder.lower(user.get("fullName")), needle),
                        builder.like(builder.lower(user.get("email")), needle),
                        builder.like(builder.lower(user.get("position")), needle),
                        builder.like(builder.lower(user.join("department", JoinType.LEFT).get("name")), needle)));
            }
            if (role != null && !role.isBlank()) {
                wanted.add(builder.equal(user.get("role"), role));
            }
            if (departmentId != null) {
                wanted.add(builder.equal(user.get("department").get("id"), departmentId));
            }
            if (active != null) {
                wanted.add(builder.equal(user.get("active"), active));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, pageable);
        Map<UUID, String> managers = userRepository
                .findAllById(page.stream().map(User::getManagerId).filter(Objects::nonNull).distinct().toList()).stream()
                .collect(Collectors.toMap(User::getId, User::getFullName));
        return PageResponse.of(page, user -> toResponse(user, managers.get(user.getManagerId())));
    }

    public record Counts(long total, long active, long admins, long itSupport) {
    }

    public Counts counts() {
        return new Counts(userRepository.count(), userRepository.countByActiveTrue(),
                userRepository.countByRole("ADMIN"), userRepository.countByRole("IT_SUPPORT"));
    }

    public record ManagerOption(UUID id, String fullName, UUID departmentId, String department) {
    }

    @Transactional(readOnly = true)
    public List<ManagerOption> managers() {
        return userRepository.findByRoleAndActiveTrueOrderByFullName("MANAGER").stream()
                .map(user -> new ManagerOption(user.getId(), user.getFullName(),
                        user.getDepartment() == null ? null : user.getDepartment().getId(), user.departmentName()))
                .toList();
    }

    public UserResponse createUser(CreateUserRequest request) {
        String email = emailPolicy.check(request.getEmail());
        if (userRepository.existsByEmail(email)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Email đã tồn tại.");
        }
        String role = normalizeRole(request.getRole());
        PasswordPolicy.check(request.getPassword());

        // The administrator chose this password, so the person replaces it at first sign-in.
        User user = User.builder()
                .fullName(request.getFullName().trim())
                .email(email)
                .password(passwordEncoder.encode(request.getPassword()))
                .role(role)
                .active(true)
                .position(blankToNull(request.getPosition()))
                .department(departmentOf(request.getDepartmentId()))
                .phone(blankToNull(request.getPhone()))
                .mustChangePassword(true)
                .createdAt(LocalDateTime.now())
                .build();
        return toResponse(userRepository.save(user));
    }

    /**
     * A new sign-in e-mail, e.g. one created with a typo. It must be a company address
     * nobody else uses. Tokens carry the e-mail, so sessions opened before end
     * (password_changed_at is what the account check compares); the other services move
     * their rows keyed by e-mail on user.email-changed.
     */
    @Transactional
    public UserResponse updateEmail(UUID id, String newEmail) {
        User user = findUser(id);
        String email = emailPolicy.check(newEmail);
        String previous = user.getEmail();
        if (email.equalsIgnoreCase(previous)) {
            return toResponse(user);
        }
        userRepository.findByEmailIgnoreCase(email).filter(other -> !other.getId().equals(id)).ifPresent(other -> {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Email đã tồn tại.");
        });
        LocalDateTime now = LocalDateTime.now();
        user.setEmail(email);
        user.setPasswordChangedAt(now);
        user.setUpdatedAt(now);
        UserResponse response = toResponse(userRepository.save(user));
        events.publish(Events.USER_EMAIL_CHANGED, new Events.UserEmailChanged(id, previous, email));
        notify(id, "Email đăng nhập đã đổi",
                "Quản trị viên đã đổi email đăng nhập của bạn thành " + email + ". Hãy đăng nhập lại bằng email mới.",
                "/profile");
        return response;
    }

    /** Name and HR details, edited by an administrator. */
    public UserResponse updateDetails(UUID id, UpdateUserRequest request) {
        User user = findUser(id);
        user.setFullName(request.fullName().trim());
        user.setPosition(blankToNull(request.position()));
        user.setDepartment(departmentOf(request.departmentId()));
        user.setPhone(blankToNull(request.phone()));
        user.setUpdatedAt(LocalDateTime.now());
        return toResponse(userRepository.save(user));
    }

    /**
     * A new temporary password, returned once. Sessions open with the old password
     * end, and the person must choose their own password at the next sign-in.
     */
    public ResetPasswordResponse resetPassword(UUID id) {
        User user = findUser(id);
        String temporary = PasswordPolicy.temporary();
        user.setPassword(passwordEncoder.encode(temporary));
        user.setMustChangePassword(true);
        user.setPasswordChangedAt(LocalDateTime.now());
        user.setUpdatedAt(LocalDateTime.now());
        userRepository.save(user);
        return new ResetPasswordResponse(temporary);
    }

    public UserResponse updateRole(UUID id, String role) {
        User user = findUser(id);
        user.setRole(normalizeRole(role));
        return toResponse(userRepository.save(user));
    }

    /**
     * Sets the direct manager. Only a MANAGER account can be one, nobody manages
     * themselves, and the chain must not loop back (A manages B manages A).
     */
    @Transactional
    public UserResponse setManager(UUID id, UUID managerId) {
        User user = findUser(id);
        UUID previousId = user.getManagerId();
        if (managerId == null) {
            user.setManagerId(null);
            UserResponse response = toResponse(userRepository.save(user));
            announceManagerChange(user, previousId, null);
            return response;
        }
        if (managerId.equals(id)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Một người không thể tự làm quản lý của mình.");
        }
        User manager = findUser(managerId);
        if (!"MANAGER".equals(manager.getRole())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Người được chọn không có vai trò Quản lý.");
        }
        UUID cursor = manager.getManagerId();
        for (int depth = 0; cursor != null && depth < 50; depth++) {
            if (cursor.equals(id)) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Không thể gán: quan hệ quản lý sẽ bị vòng lặp.");
            }
            cursor = userRepository.findById(cursor).map(User::getManagerId).orElse(null);
        }
        user.setManagerId(managerId);
        UserResponse response = toResponse(userRepository.save(user));
        announceManagerChange(user, previousId, manager);
        return response;
    }

    /**
     * The employee, the new manager and the previous one learn who now decides on
     * the employee's leave. Pending requests follow too: LeaveService checks the
     * manager when a request is decided, not when it was sent.
     */
    private void announceManagerChange(User employee, UUID previousId, User next) {
        UUID nextId = next == null ? null : next.getId();
        if (Objects.equals(previousId, nextId)) {
            return;
        }
        String name = employee.getFullName();
        if (next == null) {
            notify(employee.getId(), "Thay đổi người duyệt đơn nghỉ",
                    "Bạn chưa có quản lý trực tiếp; đơn nghỉ phép của bạn, kể cả đơn đang chờ, do quản trị viên duyệt.",
                    "/leave");
        } else {
            notify(employee.getId(), "Thay đổi quản lý trực tiếp",
                    "Quản lý trực tiếp của bạn là " + next.getFullName()
                            + "; đơn nghỉ phép của bạn, kể cả đơn đang chờ, do người này duyệt.",
                    "/leave");
            notify(next.getId(), "Bạn được giao quản lý " + name,
                    name + " được giao cho bạn quản lý trực tiếp; đơn nghỉ phép của " + name
                            + ", kể cả đơn đang chờ, chuyển đến bạn duyệt.",
                    "/approvals");
        }
        if (previousId != null) {
            notify(previousId, name + " không còn do bạn quản lý",
                    "Đơn nghỉ phép của " + name + " từ nay "
                            + (next == null ? "do quản trị viên duyệt." : "do " + next.getFullName() + " duyệt."),
                    "/approvals");
        }
    }

    private void notify(UUID userId, String title, String body, String href) {
        events.publish(Events.NOTIFICATION_REQUESTED,
                new Events.NotificationRequested(userId, List.of(), title, body, href));
    }

    public UserResponse setActive(UUID id, boolean active) {
        User user = findUser(id);
        user.setActive(active);
        return toResponse(userRepository.save(user));
    }

    private User findUser(UUID id) {
        return userRepository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy người dùng."));
    }

    private String normalizeRole(String role) {
        String normalized = role == null ? "" : role.trim().toUpperCase();
        if (!ROLES.contains(normalized)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vai trò không hợp lệ.");
        }
        return normalized;
    }

    private Department departmentOf(UUID id) {
        return id == null ? null : departments.find(id);
    }

    private UserResponse toResponse(User user) {
        return toResponse(user, user.getManagerId() == null ? null
                : userRepository.findById(user.getManagerId()).map(User::getFullName).orElse(null));
    }

    private static UserResponse toResponse(User user, String managerName) {
        return new UserResponse(
                user.getId(),
                user.getFullName(),
                user.getEmail(),
                user.getRole(),
                user.isActive(),
                user.getCreatedAt(),
                user.getManagerId(),
                managerName,
                user.getPosition(),
                user.getDepartment() == null ? null : user.getDepartment().getId(),
                user.departmentName(),
                user.getPhone(),
                user.isMustChangePassword()
        );
    }

    static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }
}
