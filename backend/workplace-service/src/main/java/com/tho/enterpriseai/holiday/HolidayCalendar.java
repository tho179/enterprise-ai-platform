package com.tho.enterpriseai.holiday;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.feed.WorkFeed;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.DayOfWeek;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Which days are worked: Monday to Friday, except public holidays. The
 * administrator enters the holidays of a year once they are announced. A change
 * applies to leave requests sent from then on; requests already sent keep the
 * number of days the employee and the manager agreed on.
 */
@Service
public class HolidayCalendar {

    private final PublicHolidayRepository holidays;
    private final WorkFeed workFeed;
    private final Clock clock;

    public HolidayCalendar(PublicHolidayRepository holidays, WorkFeed workFeed, Clock clock) {
        this.holidays = holidays;
        this.workFeed = workFeed;
        this.clock = clock;
    }

    /** Working days between start and end, both included. */
    @Transactional(readOnly = true)
    public double workingDays(LocalDate start, LocalDate end) {
        Set<LocalDate> off = holidays.findByDayBetweenOrderByDay(start, end).stream()
                .map(PublicHoliday::getDay).collect(Collectors.toSet());
        return Stream.iterate(start, day -> !day.isAfter(end), day -> day.plusDays(1))
                .filter(day -> !isWeekend(day) && !off.contains(day))
                .count();
    }

    @Transactional(readOnly = true)
    public List<PublicHoliday> ofYear(Integer year) {
        int wanted = year == null ? LocalDate.now(clock).getYear() : year;
        return holidays.findByDayBetweenOrderByDay(LocalDate.of(wanted, 1, 1), LocalDate.of(wanted, 12, 31));
    }

    @Transactional
    public PublicHoliday add(LocalDate day, String name) {
        if (isWeekend(day)) {
            throw ApiException.badRequest("HOLIDAY_ON_WEEKEND",
                    "Ngày này là thứ Bảy hoặc Chủ nhật; hãy nhập ngày nghỉ bù trong tuần.");
        }
        if (holidays.existsById(day)) {
            throw ApiException.conflict("HOLIDAY_EXISTS", "Ngày này đã có trong lịch nghỉ lễ.");
        }
        PublicHoliday holiday = holidays.save(new PublicHoliday(day, name.trim()));
        workFeed.holidayChanged(holiday, true);
        return holiday;
    }

    @Transactional
    public void remove(LocalDate day) {
        PublicHoliday holiday = holidays.findById(day)
                .orElseThrow(() -> ApiException.notFound("Ngày này không có trong lịch nghỉ lễ."));
        holidays.delete(holiday);
        workFeed.holidayChanged(holiday, false);
    }

    private static boolean isWeekend(LocalDate day) {
        return day.getDayOfWeek() == DayOfWeek.SATURDAY || day.getDayOfWeek() == DayOfWeek.SUNDAY;
    }
}
