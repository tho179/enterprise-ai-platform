package com.tho.enterpriseai.report;

import com.tho.enterpriseai.config.PageResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.UUID;

@RestController
@RequestMapping("/api/reports")
public class ReportController {

    private final ReportService service;

    public ReportController(ReportService service) {
        this.service = service;
    }

    @GetMapping("/summary")
    public ReportService.Summary summary(
            @RequestParam(required = false) Integer year,
            @RequestParam(required = false) UUID departmentId
    ) {
        return service.summary(year, departmentId);
    }

    /** Leave of each person in the viewer's scope, one page at a time. */
    @GetMapping("/employees")
    public PageResponse<ReportService.EmployeeLeave> employees(
            @RequestParam(required = false) Integer year,
            @RequestParam(required = false) UUID departmentId,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "10") int size
    ) {
        return service.employees(year, departmentId, q, page, size);
    }
}
