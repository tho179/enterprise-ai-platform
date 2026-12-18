package com.tho.enterpriseai.config;

import com.tho.enterpriseai.document.DocumentComparisonService;
import com.tho.enterpriseai.document.DocumentController;
import com.tho.enterpriseai.document.DocumentReviewController;
import com.tho.enterpriseai.document.DocumentReviewService;
import com.tho.enterpriseai.document.DocumentService;
import com.tho.enterpriseai.document.IngestionController;
import com.tho.enterpriseai.document.KbSourceService;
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
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * document-service's role rules, through its real security chain and a token signed
 * like identity-service signs it. Account checks (locked, password changed) are the
 * gateway's and are tested in identity-service.
 */
@WebMvcTest(controllers = {DocumentController.class, DocumentReviewController.class, IngestionController.class})
@Import({SecurityConfig.class, JwtService.class, SecurityRulesTest.WebSecurity.class})
@TestPropertySource(properties = {"jwt.secret=" + SecurityRulesTest.SECRET, "app.internal-token=test-internal"})
class SecurityRulesTest {

    static final String SECRET = "dGVzdC1vbmx5LXNlY3JldC10ZXN0LW9ubHktc2VjcmV0LXRlc3Qtb25seS1zZWNyZXQtMDAwMA==";

    /** The @WebMvcTest slice of Spring Boot 4 does not switch Spring Security on by itself. */
    @EnableWebSecurity
    static class WebSecurity {
    }

    @Autowired
    private WebApplicationContext context;
    @Autowired
    private JwtService jwt;
    @MockitoBean
    private DocumentService documentService;
    @MockitoBean
    private DocumentReviewService reviewService;
    @MockitoBean
    private DocumentComparisonService comparisons;
    @MockitoBean
    private KbSourceService kbSources;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
        when(documentService.delete(any())).thenReturn(1);
    }

    private RequestPostProcessor as(String role) {
        String token = jwt.generateToken(UUID.randomUUID(), role.toLowerCase() + "@congty.vn", "Người " + role, role);
        return request -> {
            request.addHeader("Authorization", "Bearer " + token);
            return request;
        };
    }

    @Test
    void withoutATokenOrWithAForgedOneTheApiAnswers401() throws Exception {
        mvc.perform(get("/api/documents")).andExpect(status().isUnauthorized());
        String forged = new JwtService("Zm9yZ2VkLWZvcmdlZC1mb3JnZWQtZm9yZ2VkLWZvcmdlZC1mb3JnZWQtZm9yZ2Vk", 60_000)
                .generateToken(UUID.randomUUID(), "admin@congty.vn", "X", "ADMIN");
        mvc.perform(get("/api/documents").header("Authorization", "Bearer " + forged))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void anyRoleMayReadDocuments() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER", "ADMIN")) {
            mvc.perform(get("/api/documents").with(as(role))).andExpect(status().isOk());
        }
    }

    @Test
    void anyRoleMayOpenAKnowledgeBaseCitation() throws Exception {
        // The AI service then applies the document's own readers (KbSourceService).
        mvc.perform(get("/api/documents/kb-sources/chk-1/highlighted")).andExpect(status().isUnauthorized());
        for (String role : List.of("EMPLOYEE", "IT_SUPPORT", "MANAGER", "ADMIN")) {
            mvc.perform(get("/api/documents/kb-sources/chk-1/highlighted").with(as(role))).andExpect(status().isOk());
        }
    }

    @Test
    void managersUploadButOnlyAdminChangesOrDeletesDocuments() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "IT_SUPPORT")) {
            mvc.perform(multipart("/api/documents/upload").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(multipart("/api/documents/" + id + "/versions").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(multipart("/api/documents/suggest-fields").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(multipart("/api/documents/suggest-fields").with(as("MANAGER"))).andExpect(status().is(not403()));
        // A manager gets past the HTTP rule (the service then checks ownership of a document).
        mvc.perform(multipart("/api/documents/upload").with(as("MANAGER"))).andExpect(status().is(not403()));
        mvc.perform(multipart("/api/documents/" + id + "/versions").with(as("MANAGER"))).andExpect(status().is(not403()));
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(patch("/api/documents/versions/" + id + "/current").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/documents/versions/" + id + "/retry").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/documents/" + id + "/retire").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(delete("/api/documents").contentType(MediaType.APPLICATION_JSON)
                    .content("[\"" + id + "\"]").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(delete("/api/documents").contentType(MediaType.APPLICATION_JSON)
                .content("[\"" + id + "\"]").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void onlyItStaffAndAdministratorsProposeItGuides() throws Exception {
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(post("/api/documents/it-guides").contentType(MediaType.APPLICATION_JSON).content("{}")
                    .with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(post("/api/documents/it-guides").contentType(MediaType.APPLICATION_JSON).content("{}")
                .with(as("IT_SUPPORT"))).andExpect(status().isAccepted());
    }

    @Test
    void onlyAdministratorsReview() throws Exception {
        String id = UUID.randomUUID().toString();
        for (String role : List.of("EMPLOYEE", "MANAGER")) {
            mvc.perform(get("/api/documents/reviews/pending").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/documents/versions/" + id + "/approve").with(as(role))).andExpect(status().isForbidden());
            mvc.perform(post("/api/documents/versions/" + id + "/reject").with(as(role))).andExpect(status().isForbidden());
        }
        mvc.perform(get("/api/documents/reviews/pending").with(as("ADMIN"))).andExpect(status().isOk());
    }

    @Test
    void whoeverMayUploadSeesAndSettlesTheComparison() throws Exception {
        String version = "/api/documents/versions/" + UUID.randomUUID();
        String choice = "{\"relation\":\"NEW\"}";
        mvc.perform(get(version + "/comparison").with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        mvc.perform(put(version + "/relation").contentType(MediaType.APPLICATION_JSON).content(choice)
                .with(as("EMPLOYEE"))).andExpect(status().isForbidden());
        for (String role : List.of("IT_SUPPORT", "MANAGER", "ADMIN")) {
            mvc.perform(get(version + "/comparison").with(as(role))).andExpect(status().isOk());
            mvc.perform(post(version + "/comparison").with(as(role))).andExpect(status().isOk());
            mvc.perform(put(version + "/relation").contentType(MediaType.APPLICATION_JSON).content(choice)
                    .with(as(role))).andExpect(status().isOk());
        }
    }

    private static org.hamcrest.Matcher<Integer> not403() {
        return org.hamcrest.Matchers.not(403);
    }

    @Test
    void internalPathsNeedTheInternalTokenNotAUserToken() throws Exception {
        mvc.perform(get("/internal/anything").with(as("ADMIN"))).andExpect(status().isUnauthorized());
    }
}
