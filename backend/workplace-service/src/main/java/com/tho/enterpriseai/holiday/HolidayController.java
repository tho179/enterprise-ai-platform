package com.tho.enterpriseai.holiday;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;

/** The holiday calendar: everyone reads it, the administrator edits it (SecurityConfig). */
@RestController
@RequestMapping("/api/holidays")
public class HolidayController {

    public record HolidayRequest(
            @NotNull(message = "Vui lòng chọn ngày.") LocalDate day,
            @NotBlank(message = "Vui lòng nhập tên ngày lễ.")
            @Size(max = 120, message = "Tên tối đa 120 ký tự.") String name
    ) {
    }

    private final HolidayCalendar calendar;

    public HolidayController(HolidayCalendar calendar) {
        this.calendar = calendar;
    }

    @GetMapping
    public List<PublicHoliday> list(@RequestParam(required = false) Integer year) {
        return calendar.ofYear(year);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public PublicHoliday add(@Valid @RequestBody HolidayRequest request) {
        return calendar.add(request.day(), request.name());
    }

    @DeleteMapping("/{day}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void remove(@PathVariable LocalDate day) {
        calendar.remove(day);
    }
}
