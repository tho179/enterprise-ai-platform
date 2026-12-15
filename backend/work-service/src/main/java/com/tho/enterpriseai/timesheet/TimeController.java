package com.tho.enterpriseai.timesheet;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryResponse;
import com.tho.enterpriseai.timesheet.TimeDtos.Options;
import com.tho.enterpriseai.timesheet.TimeDtos.ReviewRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.Reviewer;
import com.tho.enterpriseai.timesheet.TimeDtos.Timesheet;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.UUID;

@RestController
@RequestMapping("/api/work/time")
public class TimeController {

    private final TimeService service;

    public TimeController(TimeService service) {
        this.service = service;
    }

    @GetMapping("/mine")
    public Timesheet mine(@RequestParam LocalDate from, @RequestParam LocalDate to) {
        return service.mine(from, to);
    }

    @GetMapping("/reviewer")
    public Reviewer reviewer() {
        return service.reviewer();
    }

    @GetMapping("/options")
    public Options options() {
        return service.options();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public EntryResponse add(@Valid @RequestBody EntryRequest request) {
        return service.add(request);
    }

    @PutMapping("/{id}")
    public EntryResponse edit(@PathVariable UUID id, @Valid @RequestBody EntryRequest request) {
        return service.edit(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }

    @GetMapping("/review")
    public PageResponse<EntryResponse> toReview(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) UUID userId,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "50") int size
    ) {
        return service.toReview(status, userId, page, size);
    }

    @PostMapping("/review")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void review(@Valid @RequestBody ReviewRequest request) {
        service.review(request);
    }
}
