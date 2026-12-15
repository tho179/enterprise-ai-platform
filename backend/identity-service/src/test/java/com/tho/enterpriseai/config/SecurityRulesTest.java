package com.tho.enterpriseai.config;

import com.tho.enterpriseai.auth.AuthController;
import com.tho.enterpriseai.auth.AuthService;
import com.tho.enterpriseai.department.DepartmentController;
import com.tho.enterpriseai.department.DepartmentService;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.MeController;
import com.tho.enterpriseai.user.ProfileService;
import com.tho.enterpriseai.user.UserController;
import com.tho.enterpriseai.user.UserDirectoryController;
import com.tho.enterpriseai.user.UserRepository;
import com.tho.enterpriseai.user.UserService;
import jakarta.servlet.Filter;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.RequestPostProcessor;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;

import java.util.List;
import java.util.UUID;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** identity-service's role rules and the internal token on /internal/**. */
@WebMvcTest(controllers = {UserController.class, MeController.class, AuthController.class, UserDirectoryController.class,
        com.tho.enterpriseai.reset.PasswordResetController.class, DepartmentController.class})
@Import({SecurityConfig.class, JwtService.class, SecurityRulesTest.WebSecurity.class})
@TestPropertySource(properties = {"jwt.secret=" + SecurityRulesTest.SECRET, "app.internal-token=test-internal"})
class SecurityRulesTest {

    static final String SECRET = "dGVzdC1vbmx5LXNlY3JldC10ZXN0LW9ubHktc2VjcmV0LXRlc3Qtb25seS1zZWNyZXQtMDAwMA==";

    @EnableWebSecurity
    static class WebSecurity {
    }

    @Autowired
    private WebApplicationContext context;
    @Autowired
    private JwtService jwt;
    @MockitoBean
    private UserService userService;
    @MockitoBean
    private DepartmentService departmentService;
    @MockitoBean
    private com.tho.enterpriseai.user.EmployeeImportService employeeImport;
    @MockitoBean
    private ProfileService profileService;
    @MockitoBean
    private AuthService authService;
    @MockitoBean
    private UserRepository userRepository;
    @MockitoBean
    private com.tho.enterpriseai.reset.PasswordResetService passwordResets;
    @MockitoBean
    private com.tho.enterpriseai.user.CurrentAccount currentAccount;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
        org.mockito.Mockito.when(currentAccount.user()).thenReturn(
                com.tho.enterpriseai.user.User.builder().fullName("Quản trị").build());
    }

    private RequestPostProcessor as(String role) {
        String token = jwt.generateToken(UUID.randomUUID(), role.toLowerCase() + "@congty.vn", "Người " + role, role);
        return request -> {
            request.addHeader("Authorization", "Bearer " + token);
            return request;
        };
    }

    @Test
    void onlyAdminManagesAccounts() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(get("/api/users").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(patch("/api/users/" + id + "/role").contentType(MediaType.APPLICATION_JSON)
                    .content("{\"role\":\"ADMIN\"}").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/users/" + id + "/reset-password").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(post("/api/users/" + id + "/reset-password").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void anyoneMayAskForAPasswordResetButOnlyAdminsSeeTheRequests() throws Exception {
        mvc.perform(post("/api/auth/forgot-password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"nva@congty.vn\"}")).andExpect(status().isAccepted());
        mvc.perform(post("/api/auth/forgot-password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"khong-phai-email\"}")).andExpect(status().isBadRequest());
        for (String role : List.of("EMPLOYEE", "MANAGER", "IT_SUPPORT")) {
            mvc.perform(get("/api/users/password-reset-requests").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/users/password-reset-requests")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/users/password-reset-requests").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void everyoneReadsTheDepartmentsAndOnlyAdminsChangeThem() throws Exception {
        String body = "{\"code\":\"KT\",\"name\":\"Phòng Kỹ thuật\"}";
        for (String role : List.of("EMPLOYEE", "MANAGER", "IT_SUPPORT")) {
            mvc.perform(get("/api/departments").with(as(role))).andExpect(status().isOk());
            mvc.perform(post("/api/departments").contentType(MediaType.APPLICATION_JSON).content(body)
                    .with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/users/import").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/departments")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/departments").contentType(MediaType.APPLICATION_JSON).content(body)
                .with(as("ADMIN"))).andExpect(status().isCreated());
    }

    @Test
    void everyoneReachesTheirOwnProfile() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER", "ADMIN")) {
            mvc.perform(get("/api/me").with(as(role))).andExpect(status().isOk());
        }
        mvc.perform(get("/api/me")).andExpect(status().isUnauthorized());
    }

    @Test
    void theAccountListIsForServicesWithTheInternalTokenOnly() throws Exception {
        mvc.perform(get("/internal/users")).andExpect(status().isUnauthorized());
        mvc.perform(get("/internal/users").with(as("ADMIN"))).andExpect(status().isUnauthorized());
        mvc.perform(get("/internal/users").header("X-Internal-Token", "wrong")).andExpect(status().isUnauthorized());
        mvc.perform(get("/internal/users").header("X-Internal-Token", "test-internal")).andExpect(status().isOk());
    }
}
