package com.tho.enterpriseai.config;

import com.tho.enterpriseai.ai.AiGatewayController;
import com.tho.enterpriseai.ai.AiGatewayService;
import com.tho.enterpriseai.document.DocumentController;
import com.tho.enterpriseai.document.DocumentService;
import com.tho.enterpriseai.security.JwtAuthenticationFilter;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserController;
import com.tho.enterpriseai.user.UserRepository;
import com.tho.enterpriseai.user.UserService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import jakarta.servlet.Filter;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.test.web.servlet.request.RequestPostProcessor;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Role rules of SecurityConfig, exercised through the real JwtAuthenticationFilter:
 * a bearer token is mapped to a user whose role decides what the request may do.
 */
@WebMvcTest(controllers = {DocumentController.class, UserController.class, AiGatewayController.class,
        com.tho.enterpriseai.chat.QaSuggestionController.class, com.tho.enterpriseai.user.MeController.class})
@Import({SecurityConfig.class, JwtAuthenticationFilter.class, SecurityConfigTest.WebSecurity.class})
class SecurityConfigTest {

    /** The @WebMvcTest slice of Spring Boot 4 does not switch Spring Security on by itself. */
    @EnableWebSecurity
    static class WebSecurity {
    }

    @Autowired
    private WebApplicationContext context;

    private MockMvc mvc;

    @MockitoBean
    private JwtService jwtService;
    @MockitoBean
    private UserRepository userRepository;
    @MockitoBean
    private DocumentService documentService;
    @MockitoBean
    private UserService userService;
    @MockitoBean
    private AiGatewayService aiGatewayService;
    @MockitoBean
    private com.tho.enterpriseai.chat.ChatHistoryService chatHistoryService;
    @MockitoBean
    private com.tho.enterpriseai.ai.AiMonitoringService aiMonitoringService;
    @MockitoBean
    private com.tho.enterpriseai.chat.QaSuggestionService qaSuggestionService;
    @MockitoBean
    private com.tho.enterpriseai.user.ProfileService profileService;

    @BeforeEach
    void tokens() {
        // Only the security filter chain, as in the running application: the JWT
        // filter runs inside it. (MockMvc would otherwise also register the JWT
        // filter on its own, ahead of the chain, which then skips it.)
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
        for (String role : List.of("ADMIN", "MANAGER", "EMPLOYEE")) {
            String email = role.toLowerCase() + "@congty.vn";
            User user = new User();
            user.setId(UUID.randomUUID());
            user.setEmail(email);
            user.setRole(role);
            user.setActive(true);
            when(jwtService.extractEmail("token-" + role)).thenReturn(email);
            when(jwtService.isTokenValid("token-" + role, email)).thenReturn(true);
            when(userRepository.findByEmail(email)).thenReturn(Optional.of(user));
        }
        User locked = new User();
        locked.setEmail("locked@congty.vn");
        locked.setRole("ADMIN");
        locked.setActive(false);
        when(jwtService.extractEmail("token-LOCKED")).thenReturn("locked@congty.vn");
        when(jwtService.isTokenValid("token-LOCKED", "locked@congty.vn")).thenReturn(true);
        when(userRepository.findByEmail("locked@congty.vn")).thenReturn(Optional.of(locked));
        // Password set by an administrator, not yet replaced.
        User pending = new User();
        pending.setEmail("pending@congty.vn");
        pending.setRole("EMPLOYEE");
        pending.setActive(true);
        pending.setMustChangePassword(true);
        when(jwtService.extractEmail("token-PENDING")).thenReturn("pending@congty.vn");
        when(jwtService.isTokenValid("token-PENDING", "pending@congty.vn")).thenReturn(true);
        when(userRepository.findByEmail("pending@congty.vn")).thenReturn(Optional.of(pending));
        // A token issued an hour before the password was changed.
        User changed = new User();
        changed.setEmail("changed@congty.vn");
        changed.setRole("EMPLOYEE");
        changed.setActive(true);
        changed.setPasswordChangedAt(java.time.LocalDateTime.now());
        when(jwtService.extractEmail("token-STALE")).thenReturn("changed@congty.vn");
        when(jwtService.isTokenValid("token-STALE", "changed@congty.vn")).thenReturn(true);
        when(jwtService.extractIssuedAt("token-STALE")).thenReturn(new java.util.Date(System.currentTimeMillis() - 3_600_000));
        when(userRepository.findByEmail("changed@congty.vn")).thenReturn(Optional.of(changed));
        when(aiGatewayService.chat(any())).thenReturn(Map.of("answer", "ok"));
        when(documentService.delete(any())).thenReturn(1);
    }

    private static RequestPostProcessor as(String role) {
        return request -> {
            request.addHeader("Authorization", "Bearer token-" + role);
            return request;
        };
    }

    @Test
    void withoutATokenEveryApiAnswers401() throws Exception {
        mvc.perform(get("/api/documents")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/ai/chat").contentType(MediaType.APPLICATION_JSON).content("{\"query\":\"q\"}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void aLockedAccountIsRejectedEvenWithAValidToken() throws Exception {
        mvc.perform(get("/api/documents").with(as("LOCKED"))).andExpect(status().isUnauthorized());
    }

    @Test
    void anyRoleMayReadDocumentsAndAskTheAssistant() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER", "ADMIN")) {
            mvc.perform(get("/api/documents").with(as(role))).andExpect(status().isOk());
            mvc.perform(post("/api/ai/chat").contentType(MediaType.APPLICATION_JSON)
                    .content("{\"query\":\"q\"}").with(as(role))).andExpect(status().isOk());
        }
    }

    @Test
    void onlyAdminMayChangeDocuments() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(multipart("/api/documents/upload").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(multipart("/api/documents/" + id + "/versions").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(patch("/api/documents/versions/" + id + "/current").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/documents/versions/" + id + "/retry").with(as(role))).andExpect(status().isForbidden());
            // DELETE /api/documents (ids in the body) is covered by "/api/documents/**".
            mvc.perform(delete("/api/documents").contentType(MediaType.APPLICATION_JSON)
                    .content("[\"" + id + "\"]").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(delete("/api/documents").contentType(MediaType.APPLICATION_JSON)
                .content("[\"" + id + "\"]").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void onlyAdminMayManageUsersAndReadTheAuditLog() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(get("/api/users").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(patch("/api/users/" + UUID.randomUUID() + "/role")
                    .contentType(MediaType.APPLICATION_JSON).content("{\"role\":\"ADMIN\"}").with(as(role)))
                    .andExpect(status().isForbidden());
            mvc.perform(get("/api/ai/audit").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(get("/api/ai/monitoring").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/ai/audit").with(as("ADMIN"))).andExpect(status().isOk());
        mvc.perform(get("/api/ai/monitoring").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void onlyReviewersSeeTheSuggestionQueue() throws Exception {
        for (String role : List.of("EMPLOYEE")) {
            mvc.perform(get("/api/knowledge/suggestions").with(as(role))).andExpect(status().isForbidden());
        }
        for (String role : List.of("MANAGER", "ADMIN")) {
            mvc.perform(get("/api/knowledge/suggestions").with(as(role))).andExpect(status().isOk());
        }
        mvc.perform(get("/api/knowledge/suggestions")).andExpect(status().isUnauthorized());
    }

    @Test
    void anAdminSetPasswordMustBeChangedBeforeAnythingElse() throws Exception {
        mvc.perform(get("/api/documents").with(as("PENDING"))).andExpect(status().isForbidden());
        mvc.perform(post("/api/ai/chat").contentType(MediaType.APPLICATION_JSON)
                .content("{\"query\":\"q\"}").with(as("PENDING"))).andExpect(status().isForbidden());
        mvc.perform(get("/api/me").with(as("PENDING"))).andExpect(status().isOk());
        mvc.perform(patch("/api/me/password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"currentPassword\":\"Tam12345\",\"newPassword\":\"Moi123456\"}").with(as("PENDING")))
                .andExpect(status().isOk());
    }

    @Test
    void aTokenIssuedBeforeThePasswordChangeNoLongerWorks() throws Exception {
        mvc.perform(get("/api/documents").with(as("STALE"))).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/me").with(as("STALE"))).andExpect(status().isUnauthorized());
    }

    @Test
    void onlyAdminMayEditAccountsOrResetPasswords() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(post("/api/users/" + id + "/reset-password").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(patch("/api/users/" + id).contentType(MediaType.APPLICATION_JSON)
                    .content("{\"fullName\":\"X\"}").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(post("/api/users/" + id + "/reset-password").with(as("ADMIN"))).andExpect(status().isOk());
        // Everyone reaches their own profile.
        for (String role : List.of("EMPLOYEE", "MANAGER", "ADMIN")) {
            mvc.perform(get("/api/me").with(as(role))).andExpect(status().isOk());
        }
    }
}
