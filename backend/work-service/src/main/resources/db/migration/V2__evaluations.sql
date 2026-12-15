-- Periodic evaluation: criteria per department, one evaluation per person and period (ADR 0018).

CREATE TABLE evaluation_criteria (
    id uuid PRIMARY KEY,
    -- NULL: the company's default, used by departments without criteria of their own.
    department_id uuid,
    name character varying(200) NOT NULL,
    description character varying(500),
    weight integer NOT NULL CHECK (weight BETWEEN 1 AND 100),
    sort_order integer NOT NULL
);
CREATE INDEX idx_criteria_department ON evaluation_criteria (department_id);

-- A starting point the administrator replaces on the evaluation page.
INSERT INTO evaluation_criteria (id, department_id, name, description, weight, sort_order) VALUES
    (gen_random_uuid(), NULL, 'Mức độ hoàn thành công việc', 'Khối lượng và tiến độ so với việc được giao', 40, 0),
    (gen_random_uuid(), NULL, 'Chất lượng công việc', 'Kết quả đúng yêu cầu, ít phải làm lại', 30, 1),
    (gen_random_uuid(), NULL, 'Phối hợp và chủ động', 'Hỗ trợ đồng nghiệp, báo sớm khi có vướng mắc', 20, 2),
    (gen_random_uuid(), NULL, 'Tuân thủ quy định', 'Giờ làm, quy trình và nội quy công ty', 10, 3);

CREATE TABLE evaluation_periods (
    id uuid PRIMARY KEY,
    name character varying(120) NOT NULL UNIQUE,
    start_date date NOT NULL,
    end_date date NOT NULL,
    self_due date NOT NULL,
    review_due date NOT NULL,
    status character varying(16) NOT NULL CHECK (status IN ('OPEN', 'CLOSED')),
    created_at timestamp without time zone NOT NULL,
    closed_at timestamp without time zone,
    CHECK (start_date <= end_date AND end_date <= self_due AND self_due <= review_due)
);

CREATE TABLE evaluations (
    id uuid PRIMARY KEY,
    version bigint NOT NULL,
    period_id uuid NOT NULL REFERENCES evaluation_periods (id),
    employee_id uuid NOT NULL REFERENCES user_directory (id),
    -- Who scores; NULL: the administrators, for a person without a manager or department head.
    reviewer_id uuid REFERENCES user_directory (id),
    status character varying(16) NOT NULL CHECK (status IN ('SELF', 'REVIEW', 'FEEDBACK', 'DONE')),
    self_comment character varying(2000),
    self_submitted_at timestamp without time zone,
    manager_comment character varying(2000),
    reviewed_at timestamp without time zone,
    -- The system's figures (JSON) as the manager saw them when scoring.
    figures text,
    final_score double precision,
    employee_agrees boolean,
    employee_response character varying(2000),
    responded_at timestamp without time zone,
    UNIQUE (period_id, employee_id)
);
CREATE INDEX idx_evaluations_employee ON evaluations (employee_id);
CREATE INDEX idx_evaluations_reviewer ON evaluations (reviewer_id, status);

-- The criteria as they were when the period opened: later changes do not touch a running evaluation.
CREATE TABLE evaluation_scores (
    id uuid PRIMARY KEY,
    evaluation_id uuid NOT NULL REFERENCES evaluations (id) ON DELETE CASCADE,
    name character varying(200) NOT NULL,
    description character varying(500),
    weight integer NOT NULL,
    sort_order integer NOT NULL,
    self_score integer CHECK (self_score BETWEEN 1 AND 5),
    manager_score integer CHECK (manager_score BETWEEN 1 AND 5)
);
CREATE INDEX idx_scores_evaluation ON evaluation_scores (evaluation_id);
