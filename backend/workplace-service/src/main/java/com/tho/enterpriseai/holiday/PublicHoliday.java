package com.tho.enterpriseai.holiday;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDate;

/** A weekday off with pay: it costs the employee no leave. */
@Entity
@Table(name = "public_holidays")
@Getter
@NoArgsConstructor
@AllArgsConstructor
public class PublicHoliday {

    @Id
    private LocalDate day;

    @Column(nullable = false, length = 120)
    private String name;
}
