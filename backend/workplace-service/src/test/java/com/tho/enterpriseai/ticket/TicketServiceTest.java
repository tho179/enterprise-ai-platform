package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.ai.AiGatewayClient;
import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.feed.WorkFeed;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.ticket.TicketDtos.CreateTicketRequest;
import com.tho.enterpriseai.ticket.TicketDtos.TicketResponse;
import com.tho.enterpriseai.user.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.client.ResourceAccessException;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class TicketServiceTest {

    private final Clock clock = Clock.fixed(Instant.parse("2026-11-23T03:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));
    private final TicketRepository repository = mock(TicketRepository.class);
    private final CurrentAccount currentUser = mock(CurrentAccount.class);
    private final NotificationService notifications = mock(NotificationService.class);
    private final AiGatewayClient ai = mock(AiGatewayClient.class);
    private final ApprovalLog approvals = mock(ApprovalLog.class);
    private final Path uploads = createUploads();
    private final TicketAttachmentStore store = new TicketAttachmentStore(uploads.toString());
    private final WorkFeed workFeed = mock(WorkFeed.class);
    private final TicketService service =
            new TicketService(repository, currentUser, notifications, ai, approvals, store, workFeed, clock);

    private static Path createUploads() {
        try {
            return Files.createTempDirectory("ticket-uploads");
        } catch (java.io.IOException exception) {
            throw new IllegalStateException(exception);
        }
    }

    private final User employee = user("Nguyễn Văn A", "EMPLOYEE");
    private final User it = user("Phạm Đức Long", "IT_SUPPORT");
    private final User otherIt = user("Hồ Văn D", "IT_SUPPORT");

    private static User user(String name, String role) {
        return User.builder().id(UUID.randomUUID()).fullName(name).email(UUID.randomUUID() + "@congty.vn").role(role).active(true).build();
    }

    @BeforeEach
    void setUp() {
        when(repository.save(any())).thenAnswer(call -> {
            TicketEntity ticket = call.getArgument(0);
            ticket.setId(UUID.randomUUID());
            return ticket;
        });
        when(repository.nextNumber()).thenReturn(7L);
    }

    private TicketEntity ticket(String status, User assignee) {
        TicketEntity ticket = TicketEntity.builder().id(UUID.randomUUID()).ticketCode("IT-2026-0001").requester(employee)
                .assignee(assignee).title("VPN lỗi").description("Không vào được VPN").category("NETWORK")
                .priority("HIGH").status(status).createdAt(LocalDateTime.now(clock)).build();
        when(repository.findById(ticket.getId())).thenReturn(Optional.of(ticket));
        return ticket;
    }

    @Test
    void aNewTicketGetsAYearlyCodeKeepsTheAiProposalAndReachesTheItQueue() {
        when(currentUser.user()).thenReturn(employee);

        TicketResponse created = service.create(new CreateTicketRequest(
                " VPN lỗi ", "Không vào được VPN", "NETWORK", "URGENT", "", 0.87, "NETWORK", "HIGH"));

        assertEquals("IT-2026-0007", created.ticketCode());
        assertEquals("OPEN", created.status());
        assertEquals("VPN lỗi", created.title());
        assertEquals("URGENT", created.priority());       // the employee's choice wins
        assertEquals("HIGH", created.aiPriority());       // the AI's proposal is kept
        assertNull(created.attachmentName());
        verify(notifications).notifyRole(eq("IT_SUPPORT"), eq(employee.getId()), eq("Ticket mới IT-2026-0007"),
                anyString(), eq("/tickets/queue"));
    }

    @Test
    void classificationFallsBackToManualWhenTheAiServiceIsDown() {
        when(ai.post(eq("/api/v1/tickets/classify"), any())).thenThrow(new ResourceAccessException("down"));
        assertEquals(new TicketDtos.Classification("UNCLASSIFIED", "MEDIUM", 0, "none"), service.classify("VPN", ""));
    }

    @Test
    void classificationPassesTheAiAnswerThrough() {
        when(ai.post(eq("/api/v1/tickets/classify"), any()))
                .thenReturn(Map.of("category", "NETWORK", "priority", "HIGH", "confidence", 0.87, "source", "rules"));
        assertEquals(new TicketDtos.Classification("NETWORK", "HIGH", 0.87, "rules"), service.classify("VPN", ""));
    }

    @Test
    void takingATicketMovesItInProgressAndTellsTheRequester() {
        TicketEntity ticket = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(it);

        TicketResponse taken = service.assign(ticket.getId());

        assertEquals("IN_PROGRESS", taken.status());
        assertEquals("Phạm Đức Long", taken.assigneeName());
        verify(approvals).record("IT", ticket.getId(), it, "ASSIGNED", null);
        verify(notifications).notifyUser(eq(employee.getId()), anyString(), anyString(), eq("/tickets"));
    }

    @Test
    void aTicketTakenBySomeoneElseCannotBeTaken() {
        TicketEntity ticket = ticket("IN_PROGRESS", otherIt);
        when(currentUser.user()).thenReturn(it);
        assertEquals("TICKET_TAKEN", assertThrows(ApiException.class, () -> service.assign(ticket.getId())).getCode());
    }

    @Test
    void employeesCannotHandleTickets() {
        TicketEntity ticket = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(employee);
        assertEquals(HttpStatus.FORBIDDEN, assertThrows(ApiException.class, () -> service.assign(ticket.getId())).getStatus());
        assertEquals(HttpStatus.FORBIDDEN, assertThrows(ApiException.class, () -> service.suggestions(ticket.getId())).getStatus());
    }

    @Test
    void onlyATicketInProgressCanBeResolvedAndOnlyByItsHandler() {
        TicketEntity open = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(it);
        assertEquals("TICKET_STATE_CHANGED",
                assertThrows(ApiException.class, () -> service.resolve(open.getId(), "ok")).getCode());

        TicketEntity someoneElses = ticket("IN_PROGRESS", otherIt);
        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.resolve(someoneElses.getId(), "ok")).getStatus());

        TicketEntity mine = ticket("IN_PROGRESS", it);
        TicketResponse resolved = service.resolve(mine.getId(), " Cấp lại tài khoản VPN ");
        assertEquals("RESOLVED", resolved.status());
        assertEquals("Cấp lại tài khoản VPN", resolved.resolutionNote());
    }

    @Test
    void theRequesterClosesOrReopensAResolvedTicket() {
        TicketEntity ticket = ticket("RESOLVED", it);
        ticket.setResolvedAt(LocalDateTime.now(clock));
        when(currentUser.user()).thenReturn(employee);

        TicketResponse reopened = service.reopen(ticket.getId());
        assertEquals("REOPENED", reopened.status());
        assertNull(reopened.resolvedAt());
        assertEquals(1, ticket.getReopenCount());
        verify(workFeed).ticketChanged(ticket);
        verify(notifications).notifyUser(eq(it.getId()), anyString(), anyString(), eq("/tickets/queue"));

        assertEquals("TICKET_STATE_CHANGED", assertThrows(ApiException.class, () -> service.close(ticket.getId())).getCode());
    }

    @Test
    void anotherEmployeeCannotCloseOrReopenSomeoneElsesTicket() {
        TicketEntity ticket = ticket("RESOLVED", it);
        when(currentUser.user()).thenReturn(user("Lê Hoàng B", "EMPLOYEE"));
        assertThrows(ApiException.class, () -> service.close(ticket.getId()));
        assertThrows(ApiException.class, () -> service.reopen(ticket.getId()));
    }

    @Test
    @SuppressWarnings("unchecked")
    void suggestionsAskTheKbWithTheHandlersRole() {
        TicketEntity ticket = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(it);
        when(ai.post(eq("/api/v1/tickets/suggest"), any())).thenReturn(Map.of(
                "steps", List.of("Kiểm tra VPN"), "citations", List.of(Map.of("index", 1)), "source", "kb"));

        TicketDtos.Suggestion suggestion = service.suggestions(ticket.getId());

        ArgumentCaptor<Map<String, Object>> body = ArgumentCaptor.forClass(Map.class);
        verify(ai).post(eq("/api/v1/tickets/suggest"), body.capture());
        assertEquals(List.of("IT_SUPPORT", "EMPLOYEE"), body.getValue().get("user_roles"));
        assertEquals(List.of("Kiểm tra VPN"), suggestion.steps());
        assertFalse(suggestion.citations().isEmpty());
    }

    @Test
    void suggestionsReportAnAiOutageAsBadGateway() {
        TicketEntity ticket = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(it);
        when(ai.post(anyString(), any())).thenThrow(new ResourceAccessException("down"));
        assertEquals(HttpStatus.BAD_GATEWAY,
                assertThrows(ApiException.class, () -> service.suggestions(ticket.getId())).getStatus());
    }

    @Test
    void theHandlerAsksAnOutsideAiAndTheSentTextIsLogged() {
        TicketEntity ticket = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(it);
        when(ai.post(eq("/api/v1/tickets/external-help"), any())).thenReturn(Map.of(
                "available", true, "model", "gemini", "sent", "VPN lỗi 809",
                "causes", List.of("Tường lửa chặn UDP 4500"),
                "steps", List.of(Map.of("text", "Đặt lại ngăn xếp mạng", "risk", "careful"))));

        TicketDtos.ExternalHelp help = service.askExternalAi(ticket.getId(), "VPN lỗi 809", null);

        assertEquals(List.of("Tường lửa chặn UDP 4500"), help.causes());
        assertEquals(List.of(new TicketDtos.HelpStep("Đặt lại ngăn xếp mạng", "careful")), help.steps());
        verify(approvals).record("IT", ticket.getId(), it, "EXTERNAL_AI", "Mô hình gemini. Nội dung đã gửi: VPN lỗi 809");
    }

    @Test
    void whenTheCompanyAllowsNoOutsideAiNothingIsLogged() {
        TicketEntity ticket = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(it);
        when(ai.post(eq("/api/v1/tickets/external-help"), any()))
                .thenReturn(Map.of("available", false, "reason", "no_provider"));

        ApiException error = assertThrows(ApiException.class, () -> service.askExternalAi(ticket.getId(), "VPN", ""));

        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, error.getStatus());
        verify(approvals, never()).record(any(), any(), any(), any(), any());
    }

    @Test
    void theOutsideAiIsOnlyForTheItStaffAndOnlyWhileTheTicketIsOpen() {
        TicketEntity resolved = ticket("RESOLVED", it);
        when(currentUser.user()).thenReturn(it);
        assertEquals(HttpStatus.CONFLICT, assertThrows(ApiException.class,
                () -> service.externalHelpDraft(resolved.getId())).getStatus());
        TicketEntity open = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(employee);
        assertEquals(HttpStatus.FORBIDDEN, assertThrows(ApiException.class,
                () -> service.askExternalAi(open.getId(), "VPN", "")).getStatus());
        verify(ai, never()).post(anyString(), any());
    }

    @Test
    void itStaffReclassifyAndTheChangeIsLogged() {
        TicketEntity ticket = ticket("IN_PROGRESS", it);
        when(currentUser.user()).thenReturn(it);

        TicketResponse changed = service.reclassify(ticket.getId(), "ACCOUNT", "MEDIUM", "Lỗi do tài khoản hết hạn");

        assertEquals("ACCOUNT", changed.category());
        assertEquals("MEDIUM", changed.priority());
        verify(approvals).record("IT", ticket.getId(), it, "RECLASSIFIED",
                "NETWORK/HIGH → ACCOUNT/MEDIUM. Lỗi do tài khoản hết hạn");
    }

    @Test
    void employeesCannotReclassify() {
        TicketEntity ticket = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(employee);
        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.reclassify(ticket.getId(), "OTHER", "LOW", null)).getStatus());
    }

    @Test
    void theRequesterAttachesAFileThatTheItStaffCanOpen() throws Exception {
        TicketEntity ticket = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(employee);
        MockMultipartFile screenshot = new MockMultipartFile("file", "..\\loi vpn.png", "image/png", new byte[]{1, 2, 3});

        TicketResponse withFile = service.attach(ticket.getId(), screenshot);

        assertTrue(withFile.hasAttachment());
        assertEquals("loi vpn.png", withFile.attachmentName());
        assertEquals(3L, withFile.attachmentSize());
        assertTrue(Path.of(ticket.getAttachmentPath()).startsWith(uploads));

        when(currentUser.user()).thenReturn(it);
        TicketService.Attachment opened = service.attachment(ticket.getId());
        assertEquals("image/png", opened.type());
        assertEquals(3, Files.size(opened.file()));

        when(currentUser.user()).thenReturn(user("Lê Hoàng B", "EMPLOYEE"));
        assertThrows(ApiException.class, () -> service.attachment(ticket.getId()));
    }

    @Test
    void unsupportedOrOversizedFilesAreRefused() {
        TicketEntity ticket = ticket("OPEN", null);
        when(currentUser.user()).thenReturn(employee);
        assertEquals("ATTACHMENT_TYPE", assertThrows(ApiException.class, () -> service.attach(ticket.getId(),
                new MockMultipartFile("file", "setup.exe", "application/octet-stream", new byte[]{1}))).getCode());
        byte[] big = new byte[(int) TicketAttachmentStore.MAX_BYTES + 1];
        assertEquals(HttpStatus.CONTENT_TOO_LARGE, assertThrows(ApiException.class, () -> service.attach(ticket.getId(),
                new MockMultipartFile("file", "log.txt", "text/plain", big))).getStatus());
    }
}
