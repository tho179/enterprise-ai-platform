# ADR 0018 — work-service: tasks, working time and periodic evaluation

- Status: accepted (2026-12-11); amends ADR 0015 (a fifth service)
- Related: `backend/work-service`, `backend/platform-directory`,
  `workplace-service` `feed/`, `scripts/add-work-database.ps1`

## Context

A company with many people in several departments needs to see what its people
work on, how long it takes and how well it goes. Before this decision the platform
knew leave and IT tickets only, and a "department" was free text on an account.

Two ways of adding it were rejected:

- **More tables in workplace-service.** Tasks and evaluations have their own
  rules, their own users (every manager, every month) and change for other
  reasons than leave and tickets do.
- **Measuring people from what the platform already records**: questions asked,
  sign-ins, hours online. That says nothing about the work, and people stop
  asking questions once they know the questions are counted.

## Decision

1. **A fifth service with its own database** (`work_db`, port 8085): packages
   `task`, `timesheet`, `figures`, `evaluation`, `team` and `feed`. identity-service
   keeps departments: code, name, field and head.
2. **It calls nobody while serving a request.** Holidays, approved leave and
   handled tickets arrive as events from workplace-service (`holiday.changed`,
   `leave.changed`, `ticket.changed`), each with the full current state, so that
   applying one twice or late is harmless. At startup the last 400 days are read
   again from `/internal/work-feed/**`.
3. **The account copy is shared code, not shared data.** `platform-directory`
   holds what workplace-service already had (`user_directory`, the sync, the
   manager rule). Each of the two services has its own table and queue.
4. **Time is declared and confirmed.** An employee enters hours per day, on a
   task, a ticket or another activity; the manager confirms or rejects them.
   Only confirmed hours count. There is no screen capture, no idle detection and
   no counting of sign-ins.
5. **The figures are few and their formulas are shown** (`Figures`,
   `FigureQueries`):
   - required hours = (working days − public holidays − approved leave) × 8, from
     the day the account exists and up to today;
   - use of time = confirmed hours ÷ required hours;
   - on-time rate = tasks finished by their due date ÷ tasks due in the period;
   - estimate ratio = actual hours ÷ estimated hours;
   - for IT staff, the time from taking a ticket to solving it and the share of
     tickets sent back.
6. **People score, the system only shows.** An evaluation goes from the employee's
   own assessment to the manager's scores to the employee's answer. An
   administrator opens and closes the period. The figures stand beside the
   criteria and never fill in a score. No AI model scores anyone, and questions to
   the assistant are not used.
7. **Who sees what.** An employee sees their own data, a manager the people who
   report to them, a department head the department, an administrator the company.
   An administrator scores only when no reviewer can.

## Consequences

- One more JVM (about 300 MB) and one more database. An existing installation runs
  `scripts/add-work-database.ps1` once.
- The figures can lag behind a change in leave or tickets by about a second.
- Evaluations are personal data about performance: see `dpia.md`.
- Not covered: pay, seniority, a stand-in reviewer during an absence, and goals
  (KPI/OKR) set per person.
