package com.tho.enterpriseai.feed;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDate;
import java.util.UUID;

/** Copy of a leave request while it is approved; a cancelled one is removed. Why the person is away stays in workplace-service. */
@Entity
@Table(name = "approved_leaves")
@Getter
@NoArgsConstructor
@AllArgsConstructor
public class ApprovedLeave {

    @Id
    private UUID id;

    @Column(name = "user_id", nullable = false)
    private UUID userId;

    @Column(name = "start_date", nullable = false)
    private LocalDate startDate;

    @Column(name = "end_date", nullable = false)
    private LocalDate endDate;
}
