# Dataset Schema

This project stores relational-style data in multiple JSON files under the `dataset/` folder.

## Files

- `people.json`
- `roles.json`
- `teams.json`
- `services.json`
- `availability.json`
- `assignments.json`
- `assignment_change_log.json`
- `calendar_sync_state.json`
- `settings.json`

## Relational Links

- `availability.person_id` -> `people.person_id`
- `availability.service_id` -> `services.service_id`
- `assignments.person_id` -> `people.person_id`
- `assignments.role_id` -> `roles.role_id`
- `assignments.service_id` -> `services.service_id`
- `people.default_team_ids[]` -> `teams.team_id`

## Quarter Rules

- Quarter cycle starts in March.
- Quarter key format: `YYYY-QN`.
- `services.quarter_key` is required.
- `availability.quarter_key` and `assignments.quarter_key` must match the linked service.

## Sync and Override Rules

- Google Calendar sync creates baseline availability.
- Manual move/swap actions update `assignments.json` and append `assignment_change_log.json`.
- Re-sync does not overwrite manual assignment changes by default.
