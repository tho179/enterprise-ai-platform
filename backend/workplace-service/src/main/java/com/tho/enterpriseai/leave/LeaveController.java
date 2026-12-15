package com.tho.enterpriseai.leave;

import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.leave.LeaveDtos.CreateLeaveRequest;
import com.tho.enterpriseai.leave.LeaveDtos.DecisionRequest;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveBalance;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveResponse;
import jakarta.validation.Valid;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/leave-requests")
public class LeaveController {

    private final LeaveService service;

    public LeaveController(LeaveService service) {
        this.service = service;
    }

    @GetMapping
    public PageResponse<LeaveResponse> list(
            @RequestParam(defaultValue = "false") boolean mine,
            @RequestParam(required = false) List<String> status,
            @RequestParam(required = false) UUID userId,
            @RequestParam(required = false) UUID departmentId,
            @PageableDefault(size = 20, sort = "createdAt", direction = Sort.Direction.DESC) Pageable pageable
    ) {
        return service.list(mine, status, userId, departmentId, pageable);
    }

    @GetMapping("/counts")
    public LeaveService.Counts counts() {
        return service.counts();
    }

    @GetMapping("/{id}/history")
    public List<ApprovalLog.Entry> history(@PathVariable UUID id) {
        return service.history(id);
    }

    @GetMapping("/balance")
    public LeaveBalance balance() {
        return service.balance();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public LeaveResponse create(@Valid @RequestBody CreateLeaveRequest request) {
        return service.create(request);
    }

    @PatchMapping("/{id}/approve")
    public LeaveResponse approve(@PathVariable UUID id, @Valid @RequestBody(required = false) DecisionRequest body) {
        return service.approve(id, body == null ? null : body.comment());
    }

    @PatchMapping("/{id}/reject")
    public LeaveResponse reject(@PathVariable UUID id, @Valid @RequestBody(required = false) DecisionRequest body) {
        return service.reject(id, body == null ? null : body.comment());
    }

    @PatchMapping("/{id}/cancel")
    public LeaveResponse cancel(@PathVariable UUID id) {
        return service.cancel(id);
    }
}
