package com.tho.enterpriseai.figures;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.figures.FigureService.PersonFigures;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.UUID;

@RestController
@RequestMapping("/api/work/figures")
public class FigureController {

    private final FigureService service;

    public FigureController(FigureService service) {
        this.service = service;
    }

    @GetMapping("/me")
    public PersonFigures mine(@RequestParam LocalDate from, @RequestParam LocalDate to) {
        return service.mine(from, to);
    }

    @GetMapping
    public PageResponse<PersonFigures> team(
            @RequestParam LocalDate from,
            @RequestParam LocalDate to,
            @RequestParam(required = false) UUID departmentId,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return service.team(from, to, departmentId, q, page, size);
    }
}
