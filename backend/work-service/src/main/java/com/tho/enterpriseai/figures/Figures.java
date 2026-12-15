package com.tho.enterpriseai.figures;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * What the system counted for one person in a period. The ratios are null when
 * there is nothing to divide by: "no task was due" is not "0 % on time". They
 * inform the manager; they are not a score.
 *
 * @param requiredHours        working days without public holidays and approved leave, times 8
 * @param tasksDue             tasks due in the period, the cancelled ones aside
 * @param tasksOnTime          of those, handed in by the due date
 * @param estimatedHours       estimate of the tasks finished in the period
 * @param actualHours          confirmed hours spent on those tasks
 * @param ticketsReopened      of the resolved tickets, those the requester had sent back at least once
 * @param averageHandlingHours from taking a ticket to resolving it
 */
public record Figures(
        double requiredHours,
        double confirmedHours,
        double pendingHours,
        long tasksDue,
        long tasksOnTime,
        long tasksDone,
        double estimatedHours,
        double actualHours,
        long ticketsResolved,
        long ticketsReopened,
        Double averageHandlingHours
) {

    /** Confirmed hours over required hours. */
    @JsonProperty
    public Double utilisation() {
        return ratio(confirmedHours, requiredHours);
    }

    @JsonProperty
    public Double onTimeRate() {
        return ratio(tasksOnTime, tasksDue);
    }

    /** Above 1 the work took longer than estimated; null until hours on those tasks are confirmed. */
    @JsonProperty
    public Double estimateRatio() {
        return actualHours == 0 ? null : ratio(actualHours, estimatedHours);
    }

    @JsonProperty
    public Double reopenRate() {
        return ratio(ticketsReopened, ticketsResolved);
    }

    private static Double ratio(double part, double whole) {
        return whole == 0 ? null : Math.round(part / whole * 1000) / 1000.0;
    }
}
