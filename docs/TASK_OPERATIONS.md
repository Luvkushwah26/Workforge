# Task operations

The Tasks workspace preserves independent ordinary task records. New Task starts with one card; add, duplicate or remove cards and choose each title, description, project, category, assignee, priority, status and deadline independently. Submission is transactional: a rejected row creates no partial batch. Errors identify the zero-based row and retain entered values.

## Templates and filters

Use **Settings → Task Settings → Task templates** to create a one-task or multiple-task template. A template may omit its project; choose one for every row when applying it. Template authors can edit/remove their templates; settings managers can maintain shared seeded templates. These operations require `tasks.create` and preserve tasks already generated. Assignee controls require `tasks.assign`; client links require `clients.view`.

List and Kanban views accept project/category/status/priority/assignee/client/search filters. **Tag filter** matches a complete tag, case-insensitively. Save filters by name for the current account; saving the same name updates that filter. Apply or remove it from the saved-filter controls. Templates, growing reference selectors and task lists use bounded pages. Legacy array API consumers can retain opt-in pagination behavior.

## Task details

Edit title/description and task fields with the existing creator/assignee/manager restrictions plus current permissions. Checklists support completion and order; dependencies reject self-links/cycles and unfinished blockers prevent completion. Following a task does not change its assignee. Tags are reusable, normalized names.

Comments retain failed submissions and display their authors without loading the entire user directory. Comments and attachments load at most 100 per page. Downloads remain authenticated; removal preserves the storage recovery inventory. Task activity comes from structured events, including on Profile, rather than inferred update timestamps.

## Recurrence and bulk actions

Daily, weekly, monthly and custom-interval rules run only through the explicit central [scheduler](SCHEDULER.md). Monthly rules retain a sensible month-end anchor. Unique occurrence records and locks prevent duplicate creation. Each run processes a bounded number of rules, rather than creating endless startup tasks.

Select task rows for atomic status, assignee, priority or category updates. The server validates each target's mutation permission and dependency state; hiding a button is not authorization. Assignment permission does not by itself grant permission to edit an unrelated task.
