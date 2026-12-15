package com.tho.enterpriseai.config;

import com.tho.enterpriseai.holiday.HolidayCalendar;
import com.tho.enterpriseai.holiday.HolidayController;
import com.tho.enterpriseai.holiday.PublicHoliday;
import com.tho.enterpriseai.leave.LeaveController;
import com.tho.enterpriseai.leave.LeaveService;
import com.tho.enterpriseai.notification.NotificationController;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.report.ReportController;
import com.tho.enterpriseai.report.ReportService;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.ticket.TicketController;
import com.tho.enterpriseai.ticket.TicketService;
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

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** workplace-service's role rules, through its real security chain. */
@WebMvcTest(controllers = {LeaveController.class, TicketController.class, NotificationController.class, ReportController.class,
        HolidayController.class})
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
    private LeaveService leaveService;
    @MockitoBean
    private TicketService ticketService;
    @MockitoBean
    private NotificationService notificationService;
    @MockitoBean
    private ReportService reportService;

    @MockitoBean
    private HolidayCalendar holidayCalendar;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
    }

    private RequestPostProcessor as(String role) {
        String token = jwt.generateToken(UUID.randomUUID(), role.toLowerCase() + "@congty.vn", "Người " + role, role);
        return request -> {
            request.addHeader("Authorization", "Bearer " + token);
            return request;
        };
    }

    @Test
    void everyoneSeesTheirNotificationsButNotWithoutAToken() throws Exception {
        mvc.perform(get("/api/notifications")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/notifications").with(as("EMPLOYEE"))).andExpect(status().isOk());
    }

    @Test
    void onlyManagersAndAdminsReadReportsAndDecideLeave() throws Exception {
        String id = UUID.randomUUID().toString();
        mvc.perform(get("/api/reports/summary").with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        mvc.perform(patch("/api/leave-requests/" + id + "/approve").contentType(MediaType.APPLICATION_JSON)
                .content("{}").with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        for (String role : List.of("MANAGER", "ADMIN")) {
            mvc.perform(get("/api/reports/summary").with(as(role))).andExpect(status().isOk());
        }
    }

    @Test
    void onlyItStaffAndAdminsWorkTheTicketQueue() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(patch("/api/it-requests/" + id + "/assign").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(get("/api/it-requests/" + id + "/suggestions").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(get("/api/it-requests/" + id + "/external-help").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/it-requests/" + id + "/external-help").with(as(role))).andExpect(status().isForbidden());
        }
    }

    @Test
    void everyoneReadsTheHolidaysAndOnlyAdminsEditThem() throws Exception {
        LocalDate day = LocalDate.parse("2027-09-02");
        when(holidayCalendar.ofYear(any())).thenReturn(List.of(new PublicHoliday(day, "Quốc khánh")));
        mvc.perform(get("/api/holidays?year=2027").with(as("EMPLOYEE")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].day").value("2027-09-02"));
        String body = "{\"day\":\"2027-09-02\",\"name\":\"Quốc khánh\"}";
        mvc.perform(post("/api/holidays").contentType(MediaType.APPLICATION_JSON).content(body).with(as("MANAGER")))
                .andExpect(status().isForbidden());
        mvc.perform(delete("/api/holidays/2027-09-02").with(as("MANAGER"))).andExpect(status().isForbidden());
        mvc.perform(post("/api/holidays").contentType(MediaType.APPLICATION_JSON).content(body).with(as("ADMIN")))
                .andExpect(status().isCreated());
        mvc.perform(delete("/api/holidays/2027-09-02").with(as("ADMIN"))).andExpect(status().isNoContent());
    }
}
