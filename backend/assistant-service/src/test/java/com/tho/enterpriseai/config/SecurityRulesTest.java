package com.tho.enterpriseai.config;

import com.tho.enterpriseai.ai.AiGatewayController;
import com.tho.enterpriseai.ai.AiGatewayService;
import com.tho.enterpriseai.ai.AiMonitoringService;
import com.tho.enterpriseai.chat.ChatHistoryService;
import com.tho.enterpriseai.chat.QaSuggestionController;
import com.tho.enterpriseai.chat.QaSuggestionService;
import com.tho.enterpriseai.security.JwtService;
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
import java.util.Map;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** assistant-service's role rules, through its real security chain. */
@WebMvcTest(controllers = {AiGatewayController.class, QaSuggestionController.class})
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
    private AiGatewayService gateway;
    @MockitoBean
    private ChatHistoryService history;
    @MockitoBean
    private AiMonitoringService monitoring;
    @MockitoBean
    private QaSuggestionService suggestions;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
        when(gateway.chat(any())).thenReturn(Map.of("answer", "ok"));
    }

    private RequestPostProcessor as(String role) {
        String token = jwt.generateToken(UUID.randomUUID(), role.toLowerCase() + "@congty.vn", "Người " + role, role);
        return request -> {
            request.addHeader("Authorization", "Bearer " + token);
            return request;
        };
    }

    @Test
    void anyRoleMayAskButNotWithoutAToken() throws Exception {
        mvc.perform(post("/api/ai/chat").contentType(MediaType.APPLICATION_JSON).content("{\"query\":\"q\"}"))
                .andExpect(status().isUnauthorized());
        for (String role : List.of("EMPLOYEE", "MANAGER", "ADMIN")) {
            mvc.perform(post("/api/ai/chat").contentType(MediaType.APPLICATION_JSON)
                    .content("{\"query\":\"q\"}").with(as(role))).andExpect(status().isOk());
        }
    }

    @Test
    void onlyAdminReadsTheAuditAndMonitoring() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(get("/api/ai/audit").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(get("/api/ai/monitoring").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/ai/audit").with(as("ADMIN"))).andExpect(status().isOk());
        mvc.perform(get("/api/ai/monitoring").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void onlyReviewersSeeTheSuggestionQueue() throws Exception {
        mvc.perform(get("/api/knowledge/suggestions").with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        for (String role : List.of("MANAGER", "ADMIN")) {
            mvc.perform(get("/api/knowledge/suggestions").with(as(role))).andExpect(status().isOk());
        }
    }
}
