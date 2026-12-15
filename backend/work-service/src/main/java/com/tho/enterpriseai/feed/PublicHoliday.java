package com.tho.enterpriseai.feed;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDate;

/** Copy of workplace-service's holiday calendar. */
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
