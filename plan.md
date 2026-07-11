## Plan: DOCX Scheduler Output Recommendation

Establish the Python package stack and architecture for a GUI app that schedules Sunday worship teams and exports a polished table-style DOCX file. The user provided a PNG page sample, so the plan now includes concrete layout replication targets (10-column table, color-highlighted lyrics text segments, weekly date rows, and monthly section separators).

**Steps**
1. Discovery: confirm available artifacts in workspace and identify existing templates/code (completed: sample schedule files found; no source code yet).
2. Alignment: desktop GUI with customtkinter, DOCX output, and JSON relational datasets.
3. Design package stack: pandas + python-docx + docxtpl + customtkinter (+ Google API client for calendar sync).
4. Define schedule model and constraints: members, roles, quarter-based service planning, calendar-derived availability, fairness rotation, blackout dates, and service metadata.
5. Design UI in two modes: Setup Mode for heavy first-time data entry, and Maintenance Mode for small update/remove/insert workflows.
6. Exclude manual availability data entry; add Availability Sync panel with manual "Sync from Google Calendar" action.
7. Implement Google Calendar sync assumptions: one shared team calendar and Sunday-level availability outcome per person (available/unavailable).
8. Add post-sync conflict review screen so admin can resolve edge cases before final assignments.
9. Add quarter management module: create full quarter schedules at once, with custom quarter cycle starting in March.
10. Add quarter switcher UI to navigate Previous, Current, and Next quarter views for services, assignments, and availability.
11. Support cross-year custom quarter keys (Q4 spans Dec-Feb) and ensure filtering by quarter_key in list and calendar views.
12. Add quarter duplication workflow: seed next-quarter services from role templates and carry forward reusable metadata.

13. Treat Google Calendar sync as baseline availability only; enable full manual post-sync roster editing (assign, unassign, move, and swap people across roles).
14. Add drag/drop or action-based swap workflow in roster board with immediate validation feedback.
15. Preserve manual assignment changes across later sync runs unless admin explicitly chooses "rebuild from baseline" for a service or quarter.

9. Define DOCX layout mapping: 10 columns, yellow header row, gray body fill, thick outer border, multiline songs, and month separator lines.
10. Define export pipeline and validation: generate draft DOCX from dataset, compare visual fidelity against sample, then add form validation and error handling.
11. Add lightweight relational JSON persistence under dataset folder with stable IDs and integrity checks.
12. Add dataset schema versioning and migration compatibility metadata in settings.json.


### Dataset Schema Blueprint
- Folder: dataset/
- All files are JSON arrays except settings.json (single object).

1. people.json
- Purpose: person master records.
- Required fields: person_id, display_name, chinese_name, email, status, default_team_ids, role_eligibility, preferred_service_types, notes, created_at, updated_at.
- Constraints: person_id unique; email format valid; email unique among active people; role_eligibility contains existing role_ids only.

2. roles.json
- Purpose: canonical role definitions used in schedule columns.
- Required fields: role_id, role_name, role_name_zh, category, min_people, max_people, column_order, active, created_at, updated_at.
- Constraints: role_id unique; column_order unique among active roles.

3. teams.json
- Purpose: ministry teams or grouping labels.
- Required fields: team_id, team_name, team_name_zh, active, member_person_ids, created_at, updated_at.
- Constraints: team_id unique; member_person_ids must exist in people.json.

4. services.json
- Purpose: one record per scheduled worship service.
- Required fields: service_id, service_date, service_type, month_key, quarter_key, quarter_label, theme, song_items, notes, locked, created_at, updated_at.
- song_items item shape: song_id(optional), title, title_zh(optional), highlight_segments(optional list), order_index.
- Constraints: service_id unique; service_date ISO date; month_key format YYYY-MM; quarter_key required and derived from custom quarter cycle start month (March).

5. availability.json
- Purpose: person availability by service (derived from Google Calendar sync, with optional admin overrides).
- Required fields: availability_id, service_id, quarter_key, person_id, status, source, sync_batch_id, reasons, updated_at.
- status enum: available, unavailable.
- source enum: calendar_sync, manual_override.
- Constraints: unique compound key (service_id, person_id); quarter_key must match referenced service; foreign keys to services and people.

6. assignments.json
- Purpose: actual roster assignments by service and role.
- Required fields: assignment_id, service_id, quarter_key, role_id, person_id, position_index, source, baseline_sync_batch_id, override_reason, availability_conflict, notes, created_at, updated_at.
- source enum: manual, auto, swapped.
- availability_conflict enum: none, assigned_while_unavailable.
- Constraints: foreign keys to services/roles/people; quarter_key must match service; enforce max_people per role per service.

7. settings.json
- Purpose: app-level config and schema version.
- Required fields: schema_version, timezone, locale, quarter_config, output, ui, id_counters.
- quarter_config fields: quarter_start_month (March), labels, default_view (current), include_previous_quarter_for_history (true).
- output fields: docx_template_path, output_folder, page_layout.
- page_layout fields: orientation, header_fill_color, body_fill_color, border_weights, column_widths.


9. assignment_change_log.json
- Purpose: audit trail for manual post-sync edits, moves, and swaps.
- Required fields: change_id, changed_at, changed_by, service_id, quarter_key, action_type, before_assignment, after_assignment, reason, affected_sync_batch_id.
- action_type enum: assign, unassign, move, swap, bulk_rebuild_from_baseline.

8. calendar_sync_state.json
- Purpose: track Google Calendar sync metadata for audit and troubleshooting.
- Required fields: sync_batch_id, synced_at, calendar_id, sunday_range_start, sunday_range_end, imported_event_count, matched_person_count, unmatched_event_count, status, errors.

### Relationship Rules
- people.person_id referenced by availability.person_id and assignments.person_id.
- roles.role_id referenced by assignments.role_id.
- services.service_id referenced by availability.service_id and assignments.service_id.
- teams.team_id referenced by people.default_team_ids.

### Minimal Integrity Checks
1. ID uniqueness in each file.
2. Foreign key existence before save.
3. No duplicate assignment of same person to same role in same service.
4. Role capacity rules (min_people, max_people).
5. Optional fairness checks: avoid consecutive overload and unbalanced rotations.
6. Atomic write strategy: write temp + validate + replace.

### Suggested First Milestone Dataset
- 20-40 people records.
- 10 role definitions matching your 10 schedule columns.
- 8-12 upcoming services.
- availability seeded for each person-service pair.
- assignments initially empty, then filled by GUI/manual process.


**Relevant files**
- c:/Users/admin/Projects/CBCM-RC-Praise-Team-Scheduler-Application (currently empty; project scaffolding to be created after approval)

**Verification**
1. Confirm sample first-page table fidelity by visual comparison (column widths, fonts, spacing, header repetition).
2. Run assignment rule tests on edge cases (insufficient volunteers, unavailable members, conflicting role coverage).
3. Validate GUI workflows: create schedule, edit assignments, export DOCX, re-open data.
4. Validate generated DOCX in Microsoft Word and print preview with expected pagination and table boundaries.
5. Validate Google Calendar manual sync: imported records produce one availability record per person per Sunday with expected statuses.
6. Validate override workflow: admin override persists with source=manual_override and is not unintentionally overwritten without confirmation.
7. Validate quarter switcher behavior: previous/current/next quarter navigation loads correct services, availability, and assignments.
8. Validate custom quarter cycle logic for March-start quarters, including cross-year quarter (Dec-Feb).
9. Validate quarter creation workflow: creating a new quarter generates all Sundays in that quarter and initializes related records.
10. Validate post-sync manual move/swap workflow: users can reassign people between roles and services within quarter without losing changes.
11. Validate sync preservation rule: manual assignments remain intact after re-sync unless explicit rebuild action is confirmed.
12. Validate conflict handling: assigning an unavailable person is allowed with warning and logged as availability_conflict=assigned_while_unavailable.
13. Validate audit logging: every manual assign/unassign/move/swap writes assignment_change_log.json entry.


**Decisions**

### UI Interaction Spec: Move and Swap

#### Context and Entry Points
- Screen: Quarter Roster Board (grouped by Service Date and Role columns).
- Each assignment is shown as a draggable card and also has a context menu for keyboard/non-drag workflows.
- Entry points:
  1. Drag card to another role slot (Move).
  2. Right-click card -> Move To...
  3. Right-click card -> Swap With...
  4. Toolbar actions for selected card(s): Move, Swap, Unassign.

#### Shared Interaction Rules
- Availability from Google Calendar is baseline guidance, not a hard lock.
- Invalid actions are blocked only for structural constraints (missing target role, duplicate same role/person in same service).
- Soft constraints show warnings but allow confirm (unavailable person, fairness concerns, preferred-role mismatch).
- Every confirmed change writes:
  1. assignments update
  2. assignment_change_log append
  3. UI toast + undo token (single-step undo for 15 seconds)

#### Move Interaction (Single Person)
1. Initiate:
- User drags a person card or selects Move To... from context menu.

2. Target selection:
- If drag: hover target role cell highlights with state colors:
  - Green: valid with no warnings.
  - Amber: valid but warning.
  - Red: blocked.
- If menu: modal shows service/date picker + role picker + optional position index.

3. Pre-check validation on drop/confirm:
- Hard blocks:
  1. Target role inactive or not in template.
  2. Person already assigned to same role in same service.
  3. Target role at hard maximum and replace mode not selected.
- Soft warnings:
  1. Person unavailable on that Sunday.
  2. Person not in preferred role eligibility.
  3. Back-to-back overload or fairness imbalance.

4. Conflict dialog (when needed):
- Title: Move with Warnings
- Shows warning list with severity tags.
- Actions:
  1. Confirm Move (default only when no hard blocks)
  2. Confirm and Mark Override Reason (required text if unavailable)
  3. Cancel

5. Commit behavior:
- Update assignment record fields:
  - source=manual (or swapped when part of swap flow)
  - override_reason set if provided
  - availability_conflict=assigned_while_unavailable when applicable
  - baseline_sync_batch_id preserved from current quarter sync context
- Append change log action_type=move with before/after snapshot.

6. Post-commit UI:
- Updated role counts and warnings recalc immediately.
- Toast: "Moved {person} to {role} on {date}" with Undo.

#### Swap Interaction (Two People)
1. Initiate:
- Drag card over another person card and hold 500ms, or context menu -> Swap With....

2. Candidate selector:
- Same-service-first candidates shown at top.
- Cross-service swap allowed only within selected quarter and with explicit toggle.

3. Preview modal:
- Two-column preview:
  - Left: current assignments
  - Right: post-swap assignments
- Validation summary:
  1. Hard blocks (must resolve)
  2. Soft warnings (allow with confirmation)

4. Hard block rules:
- Either assignment missing at commit time (stale UI).
- Result creates duplicate person-role in same service.
- Role capacity violated when swap is asymmetrical and target capacity exceeded.

5. Soft warning rules:
- One or both people unavailable on swapped services.
- Eligibility mismatch for one or both roles.
- Fairness impact exceeds configured threshold.

6. Confirm actions:
- Swap Now
- Swap and Mark Override Reason (required if availability warning exists)
- Cancel

7. Commit behavior:
- Atomic transaction across both assignments.
- Both records update source=swapped, override_reason, availability_conflict as needed.
- Append single change log entry action_type=swap containing both before/after records.

8. Post-commit UI:
- Animate card exchange.
- Toast: "Swapped {A} and {B}" with Undo.

#### Undo/Redo and Recovery
- Undo scope: latest single move/swap/unassign action within 15 seconds.
- If undo fails due to subsequent conflicting edits, show non-blocking error and offer open change log.
- Re-sync does not undo manual move/swap changes.

#### Accessibility and Non-Drag Support
- Full parity via keyboard:
  1. Select card -> Alt+M (Move) -> Enter confirm.
  2. Select card -> Alt+S (Swap) -> choose target -> Enter confirm.
- Context menu and toolbar provide all drag actions.
- Warning dialogs are screen-reader labeled with ordered issue list.

#### Minimal Telemetry (Optional)
- Count move and swap actions per quarter.
- Track warning-confirm frequency (availability and fairness) to tune staffing rules.

- Recommended baseline stack for this use case: customtkinter + pandas + python-docx (+ docxtpl for template-driven formatting).
- Include in scope: package recommendations, implementation blueprint, and a multi-file JSON dataset under dataset folder with relational links by ID (simple local database behavior without SQLite).
- Include in scope: quarter-based planning where each roster is created for an entire quarter at once.
- Include in scope: quarter switcher for previous/current/next views of services and availability history.
- Quarter cycle configuration decided: custom quarter start month is March.

- Include in scope: Google Calendar sync is baseline only; users can manually assign, move, swap, and unassign people post-sync.
- Include in scope: manual roster edits persist across re-sync by default; explicit rebuild action is required to reset from baseline.

- Include in scope: Setup Mode data-entry interface (people, roles, teams, services) and Maintenance Mode for lightweight updates.
- Include in scope: availability from Google Calendar sync panel; exclude manual availability data-entry forms.
- Exclude for now: implementation coding, because this interaction is in plan mode.

**Further Considerations**
1. GUI choice: Option A `customtkinter` (simpler) / Option B `PySide6` (more scalable widgets) / Option C web app (`streamlit` + browser print).
2. DOCX engine choice: Option A python-docx direct table styling (full programmatic control) / Option B docxtpl template-driven rendering (easier visual fidelity and maintenance).
3. Data store choice: Option A local SQLite (`sqlmodel`) / Option B Excel/CSV (`openpyxl` + `pandas`).


---

## Completion: DOCX Export Infrastructure & ID Generation (Messages 38-40)

### Message 38: DOCX Export Complete
- ✅ docs/docx_layout_specification.md (500+ lines) — Visual specification with all colors, fonts, dimensions, cell padding, border styles
- ✅ src/scheduler_app/services/docx_config.py (~300 lines) — Configuration classes for Colors, FontSpecs, ColumnSpecs, RowHeights, BorderSpecs, PageSetup, CellPadding, Spacing, ExportConfig
- ✅ src/scheduler_app/services/docx_export.py — DocxExporter class with create_document(), add_title(), create_schedule_table(), add_legend(), save() methods
- ✅ docs/docx_export_guide.md — Quick reference with usage examples, configuration overview, validation checklist, troubleshooting

### Message 39: Awaiting Direction
- User requested "ID generation conventions with sequential method"

### Message 40: ID Generation Conventions Completed
- ✅ docs/id_generation_conventions.md (500+ lines) — Complete specification
  - Format: {prefix}_{sequence:06d} (person_000001, service_000042, etc.)
  - 8 entity types: person, role, service, team, assign, avail, change, syncevent
  - Scope: Organization-wide (person, role, change) vs Quarter-wide (service, assign, avail)
  - Sequence tracking in id_sequences.json with file-based locking
  - Bulk import helpers, collision prevention, no ID reuse
  - Export/import strategies for CSV/DOCX

- ✅ src/scheduler_app/services/id_generator.py (~450 lines) — Production implementation
  - IDGenerator class: generate_id(), generate_batch(), get_current_sequence(), set_sequence(), validate_id_format(), extract_entity_type(), extract_sequence_number()
  - IDImporter class: import_entities_with_ids(), import_entities_without_ids()
  - File-locking with filelock (atomic updates, 5-second timeout)
  - Full docstrings and __main__ example

- ✅ tests/unit/test_id_generator.py (~300 lines) — Complete test suite
  - TestIDGenerator: 20+ tests (format validation, sequential generation, batch ops)
  - TestIDImporter: 7+ tests (with/without IDs, duplicates, invalid formats)
  - TestIDConcurrency: thread-safety tests

- ✅ docs/id_generation_quick_reference.md — Developer quick-start
  - Quick start examples
  - Common tasks (create entity, bulk import, validate)
  - Configuration, testing, debugging, performance notes
  - Error handling patterns

**Design Decisions:**
- Sequential IDs (not UUIDs) for human readability and spreadsheet-friendliness
- Zero-padded 6-digit numbers (person_000001 through person_999999)
- File-based locking prevents concurrent ID collisions
- No ID reuse (deleted entities retire their ID)
- Bulk import helpers for legacy system migration
- Atomic read-increment-write pattern

**Next Pending Tasks:**
1. **Google Calendar Sync Algorithm** — Detailed specification (event-to-person matching, availability window, multi-person handling)
2. **Data Models (entities.py)** — Pydantic models with ID fields and validation
3. **JSON Storage (json_store.py)** — CRUD with integrity checks and atomic writes
4. **Services Implementation** — quarter.py, roster.py, calendar_sync.py, export.py
5. **UI Implementation** — app.py, frames, dialogs