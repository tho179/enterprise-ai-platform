package com.tho.enterpriseai.timesheet;

import com.tho.enterpriseai.feed.ApprovedLeave;
import com.tho.enterpriseai.feed.ApprovedLeaveRepository;
import com.tho.enterpriseai.feed.PublicHoliday;
import com.tho.enterpriseai.feed.PublicHolidayRepository;
import com.tho.enterpriseai.timesheet.TimeDtos.Day;
import org.springframework.stereotype.Component;

import java.time.DayOfWeek;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Which days a person has to work: Monday to Friday, except public holidays and
 * their approved leave. FigureQueries applies the same rule in SQL for many people.
 */
@Component
public class WorkCalendar {

    public static final int HOURS_PER_DAY = 8;

    static final String WORKDAY = "WORKDAY";
    static final String LEAVE = "LEAVE";

    private final PublicHolidayRepository holidays;
    private final ApprovedLeaveRepository leaves;

    public WorkCalendar(PublicHolidayRepository holidays, ApprovedLeaveRepository leaves) {
        this.holidays = holidays;
        this.leaves = leaves;
    }

    List<Day> days(UUID userId, LocalDate from, LocalDate to) {
        Map<LocalDate, String> off = holidays.findByDayBetween(from, to).stream()
                .collect(Collectors.toMap(PublicHoliday::getDay, PublicHoliday::getName));
        List<ApprovedLeave> away = leaves.ofPerson(userId, from, to);
        return from.datesUntil(to.plusDays(1)).map(day -> new Day(day, kind(day, off, away), off.get(day))).toList();
    }

    private static String kind(LocalDate day, Map<LocalDate, String> off, List<ApprovedLeave> away) {
        if (day.getDayOfWeek() == DayOfWeek.SATURDAY || day.getDayOfWeek() == DayOfWeek.SUNDAY) {
            return "WEEKEND";
        }
        if (off.containsKey(day)) {
            return "HOLIDAY";
        }
        return away.stream().anyMatch(leave -> !day.isBefore(leave.getStartDate()) && !day.isAfter(leave.getEndDate()))
                ? LEAVE : WORKDAY;
    }
}
