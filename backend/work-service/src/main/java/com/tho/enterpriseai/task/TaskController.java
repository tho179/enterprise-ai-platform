package com.tho.enterpriseai.task;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.task.TaskDtos.NoteRequest;
import com.tho.enterpriseai.task.TaskDtos.ProgressRequest;
import com.tho.enterpriseai.task.TaskDtos.TaskRequest;
import com.tho.enterpriseai.task.TaskDtos.TaskResponse;
import com.tho.enterpriseai.task.TaskDtos.UpdateResponse;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/work/tasks")
public class TaskController {

    private final TaskService service;

    public TaskController(TaskService service) {
        this.service = service;
    }

    @GetMapping
    public PageResponse<TaskResponse> list(
            @RequestParam(defaultValue = "false") boolean mine,
            @RequestParam(required = false) List<String> status,
            @RequestParam(required = false) UUID assigneeId,
            @RequestParam(defaultValue = "false") boolean overdue,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return service.list(mine, status, assigneeId, overdue, q, page, size);
    }

    @GetMapping("/counts")
    public WorkTaskRepository.Counts counts() {
        return service.counts();
    }

    @GetMapping("/{id}/history")
    public List<UpdateResponse> history(@PathVariable UUID id) {
        return service.history(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public TaskResponse create(@Valid @RequestBody TaskRequest request) {
        return service.create(request);
    }

    @PutMapping("/{id}")
    public TaskResponse edit(@PathVariable UUID id, @Valid @RequestBody TaskRequest request) {
        return service.edit(id, request);
    }

    @PatchMapping("/{id}/progress")
    public TaskResponse progress(@PathVariable UUID id, @Valid @RequestBody ProgressRequest request) {
        return service.progress(id, request.progress(), request.note());
    }

    @PatchMapping("/{id}/submit")
    public TaskResponse submit(@PathVariable UUID id, @Valid @RequestBody NoteRequest request) {
        return service.submit(id, request.note());
    }

    @PatchMapping("/{id}/accept")
    public TaskResponse accept(@PathVariable UUID id, @Valid @RequestBody NoteRequest request) {
        return service.accept(id, request.note());
    }

    @PatchMapping("/{id}/return")
    public TaskResponse sendBack(@PathVariable UUID id, @Valid @RequestBody NoteRequest request) {
        return service.sendBack(id, request.note());
    }

    @PatchMapping("/{id}/cancel")
    public TaskResponse cancel(@PathVariable UUID id, @Valid @RequestBody NoteRequest request) {
        return service.cancel(id, request.note());
    }
}
