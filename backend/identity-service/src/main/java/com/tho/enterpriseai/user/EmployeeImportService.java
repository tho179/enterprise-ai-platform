package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.department.Department;
import com.tho.enterpriseai.department.DepartmentRepository;
import org.dhatim.fastexcel.reader.ExcelReaderException;
import org.dhatim.fastexcel.reader.ReadableWorkbook;
import org.dhatim.fastexcel.reader.Row;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.text.Normalizer;
import java.time.Clock;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Accounts for many employees at once, from an Excel file whose first row names the
 * columns: họ tên, email, vai trò, phòng ban (code or name), chức vụ, điện thoại,
 * email quản lý. Every row is checked first; accounts are created only when no row
 * has an error, so a half-read file never leaves half a company behind.
 */
@Service
public class EmployeeImportService {

    static final int MAX_ROWS = 500;
    private static final Map<String, String> ROLE_NAMES = Map.of(
            "", "EMPLOYEE", "nhan vien", "EMPLOYEE", "quan ly", "MANAGER", "ho tro it", "IT_SUPPORT", "it", "IT_SUPPORT");
    private static final List<String> ROLE_CODES = List.of("EMPLOYEE", "MANAGER", "IT_SUPPORT");
    private static final String EMAIL = "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$";

    /** One row of the file. temporaryPassword is present only after the accounts were created. */
    public record RowResult(int row, String fullName, String email, String role, String department, String managerEmail,
                            List<String> errors, String temporaryPassword) {
    }

    public record Result(boolean committed, int total, int invalid, List<RowResult> rows) {
    }

    private record Line(int row, User user, String managerEmail, String departmentCell, List<String> errors) {
    }

    private final UserRepository users;
    private final DepartmentRepository departments;
    private final EmailPolicy emailPolicy;
    private final PasswordEncoder passwordEncoder;
    private final TransactionTemplate transaction;
    private final Clock clock;

    public EmployeeImportService(UserRepository users, DepartmentRepository departments, EmailPolicy emailPolicy,
                                 PasswordEncoder passwordEncoder, TransactionTemplate transaction, Clock clock) {
        this.users = users;
        this.departments = departments;
        this.emailPolicy = emailPolicy;
        this.passwordEncoder = passwordEncoder;
        this.transaction = transaction;
        this.clock = clock;
    }

    public Result run(MultipartFile file, boolean commit) {
        List<Line> lines = check(read(file));
        int invalid = (int) lines.stream().filter(line -> !line.errors().isEmpty()).count();
        if (!commit || invalid > 0) {
            return new Result(false, lines.size(), invalid, lines.stream().map(line -> toResult(line, null)).toList());
        }
        // bcrypt is slow on purpose: hash outside the transaction, on every core.
        Map<Line, String> passwords = lines.stream()
                .collect(Collectors.toMap(Function.identity(), line -> PasswordPolicy.temporary()));
        lines.parallelStream().forEach(line -> line.user().setPassword(passwordEncoder.encode(passwords.get(line))));
        transaction.executeWithoutResult(status -> create(lines));
        return new Result(true, lines.size(), 0,
                lines.stream().map(line -> toResult(line, passwords.get(line))).toList());
    }

    private void create(List<Line> lines) {
        Map<String, User> saved = new HashMap<>();
        for (Line line : lines) {
            saved.put(line.user().getEmail(), users.save(line.user()));
        }
        // The managers second: one may stand further down the same file.
        for (Line line : lines) {
            if (line.managerEmail() != null) {
                User employee = saved.get(line.user().getEmail());
                employee.setManagerId(Optional.ofNullable(saved.get(line.managerEmail()))
                        .or(() -> users.findByEmailIgnoreCase(line.managerEmail())).orElseThrow().getId());
                users.save(employee);
            }
        }
    }

    /** The data rows as cells by column key. */
    private static List<Map<String, String>> read(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw ApiException.badRequest("IMPORT_EMPTY", "Vui lòng chọn tệp Excel.");
        }
        try (ReadableWorkbook workbook = new ReadableWorkbook(file.getInputStream());
             Stream<Row> stream = workbook.getFirstSheet().openStream()) {
            List<Row> rows = stream.limit(MAX_ROWS + 2L).toList();
            Map<Integer, String> columns = rows.isEmpty() ? Map.of() : header(rows.get(0));
            if (!columns.containsValue("fullName") || !columns.containsValue("email")) {
                throw ApiException.badRequest("IMPORT_HEADER",
                        "Dòng đầu của tệp phải có cột \"Họ và tên\" và \"Email\". Hãy dùng tệp mẫu.");
            }
            if (rows.size() > MAX_ROWS + 1) {
                throw ApiException.badRequest("IMPORT_TOO_LONG",
                        "Mỗi lần nhập tối đa " + MAX_ROWS + " nhân viên; hãy tách tệp.");
            }
            List<Map<String, String>> data = new ArrayList<>();
            for (Row row : rows.subList(1, rows.size())) {
                Map<String, String> cells = new HashMap<>();
                columns.forEach((index, key) -> cells.put(key, index < row.getCellCount() ? row.getCellText(index).trim() : ""));
                if (cells.values().stream().anyMatch(text -> !text.isEmpty())) {
                    cells.put("row", String.valueOf(row.getRowNum()));
                    data.add(cells);
                }
            }
            if (data.isEmpty()) {
                throw ApiException.badRequest("IMPORT_EMPTY", "Tệp chưa có nhân viên nào.");
            }
            return data;
        } catch (IOException | ExcelReaderException unreadable) {
            throw ApiException.badRequest("IMPORT_FORMAT", "Không đọc được tệp. Hãy dùng tệp Excel (.xlsx).");
        }
    }

    private static Map<Integer, String> header(Row row) {
        Map<Integer, String> columns = new HashMap<>();
        for (int index = 0; index < row.getCellCount(); index++) {
            String key = switch (fold(row.getCellText(index))) {
                case "ho va ten", "ho ten" -> "fullName";
                case "email" -> "email";
                case "vai tro" -> "role";
                case "phong ban" -> "department";
                case "chuc vu", "chuc danh" -> "position";
                case "dien thoai", "so dien thoai" -> "phone";
                case "email quan ly", "email quan ly truc tiep" -> "manager";
                default -> null;
            };
            if (key != null) {
                columns.putIfAbsent(index, key);
            }
        }
        return columns;
    }

    private List<Line> check(List<Map<String, String>> rows) {
        Map<String, Department> catalogue = new HashMap<>();
        for (Department department : departments.findAll()) {
            catalogue.put(fold(department.getCode()), department);
            catalogue.put(fold(department.getName()), department);
        }
        LocalDateTime now = LocalDateTime.now(clock);
        List<Line> lines = new ArrayList<>();
        Map<String, String> roleByEmail = new HashMap<>();
        for (Map<String, String> cells : rows) {
            List<String> errors = new ArrayList<>();
            String fullName = cells.get("fullName");
            if (fullName.length() < 3 || fullName.length() > 120) {
                errors.add("Họ tên phải có từ 3 đến 120 ký tự.");
            }
            String email = checkEmail(cells.get("email"), errors);
            String role = roleOf(cells.getOrDefault("role", ""));
            if (role == null) {
                errors.add("Vai trò phải là Nhân viên, Quản lý hoặc Hỗ trợ IT.");
            }
            if (roleByEmail.putIfAbsent(email, role == null ? "" : role) != null) {
                errors.add("Email bị lặp trong tệp.");
            }
            String departmentCell = cells.getOrDefault("department", "");
            Department department = catalogue.get(fold(departmentCell));
            if (!departmentCell.isEmpty() && department == null) {
                errors.add("Không có phòng ban \"" + departmentCell + "\".");
            }
            String position = cells.getOrDefault("position", "");
            if (position.length() > 120) {
                errors.add("Chức vụ tối đa 120 ký tự.");
            }
            String phone = phoneOf(cells.getOrDefault("phone", ""));
            if (!phone.matches("^$|^[0-9+ ().-]{6,30}$")) {
                errors.add("Số điện thoại không hợp lệ.");
            }
            String manager = cells.getOrDefault("manager", "").toLowerCase(Locale.ROOT);
            User user = User.builder()
                    .fullName(fullName).email(email).role(role).active(true)
                    .department(department).position(UserService.blankToNull(position))
                    .phone(UserService.blankToNull(phone)).mustChangePassword(true).createdAt(now)
                    .build();
            lines.add(new Line(Integer.parseInt(cells.get("row")), user, manager.isEmpty() ? null : manager,
                    departmentCell, errors));
        }
        Map<String, String> managerByEmail = new HashMap<>();
        lines.forEach(line -> managerByEmail.put(line.user().getEmail(), line.managerEmail()));
        for (Line line : lines) {
            checkManager(line, roleByEmail, managerByEmail);
        }
        return lines;
    }

    private String checkEmail(String cell, List<String> errors) {
        String email = cell.toLowerCase(Locale.ROOT);
        if (!email.matches(EMAIL)) {
            errors.add("Email không hợp lệ.");
            return email;
        }
        try {
            emailPolicy.check(email);
        } catch (ResponseStatusException outside) {
            errors.add(outside.getReason());
            return email;
        }
        if (users.existsByEmail(email)) {
            errors.add("Email đã có tài khoản.");
        }
        return email;
    }

    /** The manager is in the file or already has an account, and is a manager. */
    private void checkManager(Line line, Map<String, String> roleByEmail, Map<String, String> managerByEmail) {
        String email = line.managerEmail();
        if (email == null) {
            return;
        }
        String role = Optional.ofNullable(roleByEmail.get(email))
                .or(() -> users.findByEmailIgnoreCase(email).filter(User::isActive).map(User::getRole))
                .orElse(null);
        if (email.equals(line.user().getEmail())) {
            line.errors().add("Một người không thể tự làm quản lý của mình.");
        } else if (!"MANAGER".equals(role)) {
            line.errors().add("Email quản lý không thuộc tài khoản nào có vai trò Quản lý.");
        } else if (loops(line.user().getEmail(), managerByEmail)) {
            line.errors().add("Quan hệ quản lý bị vòng lặp.");
        }
    }

    /** Follows the managers inside the file; an existing account cannot report to someone not created yet. */
    private static boolean loops(String email, Map<String, String> managerByEmail) {
        String cursor = managerByEmail.get(email);
        for (int steps = 0; cursor != null && steps < managerByEmail.size(); steps++) {
            if (cursor.equals(email)) {
                return true;
            }
            cursor = managerByEmail.get(cursor);
        }
        return false;
    }

    private static String roleOf(String cell) {
        String code = cell.toUpperCase(Locale.ROOT);
        return ROLE_CODES.contains(code) ? code : ROLE_NAMES.get(fold(cell));
    }

    /** Excel stores 0912345678 typed as a number without its first zero. */
    private static String phoneOf(String cell) {
        return cell.matches("^[1-9][0-9]{8}$") ? "0" + cell : cell;
    }

    /** Lower case without Vietnamese accents, single spaces. */
    static String fold(String text) {
        return Normalizer.normalize(text == null ? "" : text, Normalizer.Form.NFD)
                .replaceAll("\\p{M}", "").replace('đ', 'd').replace('Đ', 'D')
                .toLowerCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
    }

    private static RowResult toResult(Line line, String password) {
        User user = line.user();
        return new RowResult(line.row(), user.getFullName(), user.getEmail(), user.getRole(),
                user.getDepartment() == null ? line.departmentCell() : user.departmentName(), line.managerEmail(),
                line.errors(), password);
    }
}
