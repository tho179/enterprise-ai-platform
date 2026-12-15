-- Days off with pay (Labour Code 2019, Article 112; Resolution 28/2026/QH16 for 24 November).
-- Only days that fall on Monday to Friday, or the weekday given in place of a weekend one:
-- weekends are never counted as working days anyway. The administrator keeps the list up to date
-- as each year's dates are announced (Tet and the second National Day differ every year).
CREATE TABLE public_holidays (
    day date PRIMARY KEY,
    name character varying(120) NOT NULL
);

INSERT INTO public_holidays (day, name) VALUES
    ('2026-01-01', 'Tết Dương lịch'),
    ('2026-02-16', 'Tết Nguyên đán Bính Ngọ'),
    ('2026-02-17', 'Tết Nguyên đán Bính Ngọ'),
    ('2026-02-18', 'Tết Nguyên đán Bính Ngọ'),
    ('2026-02-19', 'Tết Nguyên đán Bính Ngọ'),
    ('2026-02-20', 'Tết Nguyên đán Bính Ngọ'),
    ('2026-04-27', 'Giỗ Tổ Hùng Vương (nghỉ bù)'),
    ('2026-04-30', 'Ngày Chiến thắng'),
    ('2026-05-01', 'Ngày Quốc tế Lao động'),
    ('2026-09-01', 'Quốc khánh'),
    ('2026-09-02', 'Quốc khánh'),
    ('2026-11-24', 'Ngày Văn hóa Việt Nam'),
    ('2027-01-01', 'Tết Dương lịch'),
    ('2027-02-04', 'Tết Nguyên đán Đinh Mùi'),
    ('2027-02-05', 'Tết Nguyên đán Đinh Mùi'),
    ('2027-02-08', 'Tết Nguyên đán Đinh Mùi'),
    ('2027-02-09', 'Tết Nguyên đán Đinh Mùi'),
    ('2027-02-10', 'Tết Nguyên đán Đinh Mùi'),
    ('2027-04-16', 'Giỗ Tổ Hùng Vương'),
    ('2027-04-30', 'Ngày Chiến thắng'),
    ('2027-05-03', 'Ngày Quốc tế Lao động (nghỉ bù)'),
    ('2027-09-02', 'Quốc khánh'),
    ('2027-09-03', 'Quốc khánh'),
    ('2027-11-24', 'Ngày Văn hóa Việt Nam');
