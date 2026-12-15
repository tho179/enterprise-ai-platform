package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.ticket.TicketDtos.Classification;
import com.tho.enterpriseai.ticket.TicketDtos.ClassifyRequest;
import com.tho.enterpriseai.ticket.TicketDtos.CreateTicketRequest;
import com.tho.enterpriseai.ticket.TicketDtos.ExternalHelp;
import com.tho.enterpriseai.ticket.TicketDtos.HelpDraft;
import com.tho.enterpriseai.ticket.TicketDtos.HelpRequest;
import com.tho.enterpriseai.ticket.TicketDtos.ReclassifyRequest;
import com.tho.enterpriseai.ticket.TicketDtos.ResolveRequest;
import com.tho.enterpriseai.ticket.TicketDtos.Suggestion;
import com.tho.enterpriseai.ticket.TicketDtos.TicketResponse;
import jakarta.validation.Valid;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/it-requests")
public class TicketController {

    private final TicketService service;

    public TicketController(TicketService service) {
        this.service = service;
    }

    @GetMapping
    public PageResponse<TicketResponse> list(
            @RequestParam(defaultValue = "false") boolean mine,
            @RequestParam(required = false) List<String> status,
            @RequestParam(required = false) String priority,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return service.list(mine, status, blankToNull(priority), q, page, size);
    }

    @GetMapping("/counts")
    public TicketRepository.QueueCounts counts() {
        return service.queueCounts();
    }

    @PostMapping("/classify-preview")
    public Classification classify(@Valid @RequestBody ClassifyRequest request) {
        return service.classify(request.title(), request.description());
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public TicketResponse create(@Valid @RequestBody CreateTicketRequest request) {
        return service.create(request);
    }

    @PatchMapping("/{id}/assign")
    public TicketResponse assign(@PathVariable UUID id) {
        return service.assign(id);
    }

    @GetMapping("/{id}/suggestions")
    public Suggestion suggestions(@PathVariable UUID id) {
        return service.suggestions(id);
    }

    /** What would be sent to the outside AI; nothing is sent yet. */
    @GetMapping("/{id}/external-help")
    public HelpDraft externalHelpDraft(@PathVariable UUID id) {
        return service.externalHelpDraft(id);
    }

    @PostMapping("/{id}/external-help")
    public ExternalHelp askExternalAi(@PathVariable UUID id, @Valid @RequestBody HelpRequest request) {
        return service.askExternalAi(id, request.text(), request.tried());
    }

    @PatchMapping("/{id}/resolve")
    public TicketResponse resolve(@PathVariable UUID id, @Valid @RequestBody ResolveRequest request) {
        return service.resolve(id, request.resolutionNote());
    }

    @PatchMapping("/{id}/classify")
    public TicketResponse reclassify(@PathVariable UUID id, @Valid @RequestBody ReclassifyRequest request) {
        return service.reclassify(id, request.category(), request.priority(), request.comment());
    }

    @PostMapping(value = "/{id}/attachment", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public TicketResponse attach(@PathVariable UUID id, @RequestPart("file") MultipartFile file) {
        return service.attach(id, file);
    }

    @GetMapping("/{id}/attachment")
    public ResponseEntity<FileSystemResource> attachment(@PathVariable UUID id) {
        TicketService.Attachment attachment = service.attachment(id);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.attachment()
                        .filename(attachment.name(), StandardCharsets.UTF_8).build().toString())
                .header("X-Content-Type-Options", "nosniff")
                .contentType(MediaType.parseMediaType(attachment.type()))
                .body(new FileSystemResource(attachment.file()));
    }

    @GetMapping("/{id}/history")
    public List<ApprovalLog.Entry> history(@PathVariable UUID id) {
        return service.history(id);
    }

    @PatchMapping("/{id}/close")
    public TicketResponse close(@PathVariable UUID id) {
        return service.close(id);
    }

    @PatchMapping("/{id}/reopen")
    public TicketResponse reopen(@PathVariable UUID id) {
        return service.reopen(id);
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value;
    }
}
