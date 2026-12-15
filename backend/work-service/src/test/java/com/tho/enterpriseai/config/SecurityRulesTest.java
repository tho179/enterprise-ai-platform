package com.tho.enterpriseai.config;

import com.tho.enterpriseai.evaluation.CriteriaService;
import com.tho.enterpriseai.evaluation.EvaluationController;
import com.tho.enterpriseai.evaluation.EvaluationService;
import com.tho.enterpriseai.figures.FigureController;
import com.tho.enterpriseai.figures.FigureService;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.task.TaskController;
import com.tho.enterpriseai.task.TaskService;
import com.tho.enterpriseai.team.TeamController;
import com.tho.enterpriseai.team.TeamService;
import com.tho.enterpriseai.timesheet.TimeController;
import com.tho.enterpriseai.timesheet.TimeService;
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

/** work-service's role rules, through its real security chain. */
@WebMvcTest(controllers = {TaskController.class, TimeController.class, FigureController.class,
        EvaluationController.class, TeamController.class})
@Import({SecurityConfig.class, JwtService.class, SecurityRulesTest.WebSecurity.class})
@TestPropertySource(properties = {"jwt.secret=" + SecurityRulesTest.SECRET, "app.internal-token=test-internal"})
class SecurityRulesTest {

    static final String SECRET = "dGVzdC1vbmx5LXNlY3JldC10ZXN0LW9ubHktc2VjcmV0LXRlc3Qtb25seS1zZWNyZXQtMDAwMA==";
    private static final String PERIOD = "?from=2026-12-01&to=2026-12-31";

    @EnableWebSecurity
    static class WebSecurity {
    }

    @Autowired
    private WebApplicationContext context;
    @Autowired
    private JwtService jwt;
    @MockitoBean
    private TaskService taskService;
    @MockitoBean
    private TimeService timeService;
    @MockitoBean
    private FigureService figureService;
    @MockitoBean
    private EvaluationService evaluationService;
    @MockitoBean
    private CriteriaService criteriaService;
    @MockitoBean
    private TeamService teamService;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class)).build();
    }

    private RequestPostProcessor as(String role) {
        String token = jwt.generateToken(UUID.randomUUID(), role.toLowerCase() + "@congty.vn", "Người " + role, role);
        return request -> {
            request.addHeader("Authorization", "Bearer " + token);
            return request;
        };
    }

    @Test
    void everyoneSeesTheirOwnWorkButNotWithoutAToken() throws Exception {
        mvc.perform(get("/api/work/tasks?mine=true")).andExpect(status().isUnauthorized());
        for (String path : List.of("/api/work/tasks?mine=true", "/api/work/time/mine" + PERIOD, "/api/work/figures/me" + PERIOD,
                "/api/work/time/reviewer")) {
            mvc.perform(get(path).with(as("EMPLOYEE"))).andExpect(status().isOk());
        }
    }

    @Test
    void onlyManagersAndAdminsAssignConfirmAndSeeTheFiguresOfOthers() throws Exception {
        String task = "/api/work/tasks/" + UUID.randomUUID();
        for (String role : List.of("EMPLOYEE", "IT_SUPPORT")) {
            mvc.perform(post("/api/work/tasks").contentType(MediaType.APPLICATION_JSON).content("{}").with(as(role)))
                    .andExpect(status().isForbidden());
            for (String decision : List.of("/accept", "/return", "/cancel")) {
                mvc.perform(patch(task + decision).contentType(MediaType.APPLICATION_JSON).content("{}").with(as(role)))
                        .andExpect(status().isForbidden());
            }
            mvc.perform(get("/api/work/time/review").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/work/time/review").contentType(MediaType.APPLICATION_JSON).content("{}").with(as(role)))
                    .andExpect(status().isForbidden());
            mvc.perform(get("/api/work/figures" + PERIOD).with(as(role))).andExpect(status().isForbidden());
            mvc.perform(get("/api/work/team").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/work/team").with(as("MANAGER"))).andExpect(status().isOk());
        mvc.perform(get("/api/work/figures" + PERIOD).with(as("MANAGER"))).andExpect(status().isOk());
        mvc.perform(get("/api/work/time/review").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void onlyTheAdminOpensPeriodsAndOnlyManagersScore() throws Exception {
        String evaluation = "/api/evaluations/" + UUID.randomUUID();
        String period = "/api/evaluations/periods/" + UUID.randomUUID();
        mvc.perform(post("/api/evaluations/periods").contentType(MediaType.APPLICATION_JSON).content("{}").with(as("MANAGER")))
                .andExpect(status().isForbidden());
        mvc.perform(patch(period + "/close").with(as("MANAGER"))).andExpect(status().isForbidden());
        mvc.perform(patch(period + "/close").with(as("ADMIN"))).andExpect(status().isOk());
        mvc.perform(patch(evaluation + "/review").contentType(MediaType.APPLICATION_JSON).content("{}").with(as("EMPLOYEE")))
                .andExpect(status().isForbidden());
        mvc.perform(get("/api/evaluations?periodId=" + UUID.randomUUID()).with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        mvc.perform(get("/api/evaluations/mine").with(as("EMPLOYEE"))).andExpect(status().isOk());
        mvc.perform(get(evaluation).with(as("EMPLOYEE"))).andExpect(status().isOk());
    }
}
