package com.tho.enterpriseai.evaluation;

import com.tho.enterpriseai.user.User;
import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Version;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** One person's evaluation in one period: their own view, the manager's scores, their answer to it. */
@Entity
@Table(name = "evaluations")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Evaluation {

    /** The employee assesses themselves. */
    public static final String SELF = "SELF";
    /** The manager scores. */
    public static final String REVIEW = "REVIEW";
    /** The employee reads the result and answers. */
    public static final String FEEDBACK = "FEEDBACK";
    public static final String DONE = "DONE";

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Version
    private Long version;

    @ManyToOne(fetch = FetchType.EAGER, optional = false)
    @JoinColumn(name = "period_id", nullable = false)
    private EvaluationPeriod period;

    @ManyToOne(fetch = FetchType.EAGER, optional = false)
    @JoinColumn(name = "employee_id", nullable = false)
    private User employee;

    /** null = the administrators. */
    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "reviewer_id")
    private User reviewer;

    @Column(nullable = false, length = 16)
    private String status;

    @Column(name = "self_comment", length = 2000)
    private String selfComment;

    @Column(name = "self_submitted_at")
    private LocalDateTime selfSubmittedAt;

    @Column(name = "manager_comment", length = 2000)
    private String managerComment;

    @Column(name = "reviewed_at")
    private LocalDateTime reviewedAt;

    /** The system's figures (JSON) as the manager saw them when scoring. */
    @Column(columnDefinition = "text")
    private String figures;

    /** Sum of weight times the manager's score, divided by 100: from 1 to 5. */
    @Column(name = "final_score")
    private Double finalScore;

    @Column(name = "employee_agrees")
    private Boolean employeeAgrees;

    @Column(name = "employee_response", length = 2000)
    private String employeeResponse;

    @Column(name = "responded_at")
    private LocalDateTime respondedAt;

    @OneToMany(mappedBy = "evaluation", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("sortOrder")
    @Builder.Default
    private List<EvaluationScore> scores = new ArrayList<>();
}
