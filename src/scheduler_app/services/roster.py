from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from scheduler_app.storage import IntegrityError, JSONDataStore


@dataclass
class ValidationResult:
    hard_blocks: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def can_commit(self) -> bool:
        return not self.hard_blocks


class RosterService:
    def __init__(self, store: JSONDataStore) -> None:
        self.store = store

    def list_roles(self) -> list[dict[str, Any]]:
        roles = self.store.read("roles")
        return sorted(
            [row for row in roles if row.get("active", True)],
            key=lambda row: row.get("column_order", 999),
        )

    def list_services(self, quarter_key: str) -> list[dict[str, Any]]:
        services = self.store.read("services")
        rows = [row for row in services if row.get("quarter_key") == quarter_key]
        return sorted(rows, key=lambda row: row.get("service_date", ""))

    def list_people(self) -> list[dict[str, Any]]:
        people = self.store.read("people")
        return sorted(
            [row for row in people if row.get("status", "active") == "active"],
            key=lambda row: row.get("display_name", ""),
        )

    def list_assignments(self, quarter_key: str) -> list[dict[str, Any]]:
        rows = self.store.read("assignments")
        return [row for row in rows if row.get("quarter_key") == quarter_key]

    def get_assignment(self, assignment_id: str) -> dict[str, Any] | None:
        rows = self.store.read("assignments")
        return self._find_by_id(rows, "assignment_id", assignment_id)

    def assignments_for_slot(
        self, quarter_key: str, service_id: str, role_id: str
    ) -> list[dict[str, Any]]:
        rows = self.list_assignments(quarter_key)
        return [
            row
            for row in rows
            if row.get("service_id") == service_id and row.get("role_id") == role_id
        ]

    def create_assignment(
        self,
        quarter_key: str,
        service_id: str,
        role_id: str,
        person_id: str,
        changed_by: str,
        override_reason: str = "",
    ) -> ValidationResult:
        state = self.store.load_all()
        validation = self._validate_slot_for_person(state, service_id, role_id, person_id)
        if not validation.can_commit:
            return validation

        new_row = {
            "assignment_id": self._next_assignment_id(state["assignments"]),
            "service_id": service_id,
            "quarter_key": quarter_key,
            "role_id": role_id,
            "person_id": person_id,
            "position_index": 0,
            "source": "manual",
            "baseline_sync_batch_id": "",
            "override_reason": override_reason,
            "availability_conflict": "none",
            "notes": "",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }

        availability = self._find_availability(state["availability"], service_id, person_id)
        if availability and availability.get("status") == "unavailable":
            new_row["availability_conflict"] = "assigned_while_unavailable"

        state["assignments"].append(new_row)
        self._append_change_log(
            state=state,
            action_type="assign",
            changed_by=changed_by,
            service_id=service_id,
            quarter_key=quarter_key,
            before=None,
            after=dict(new_row),
            reason=override_reason,
            affected_sync_batch_id="",
        )
        self._persist_state(state)
        return validation

    def validate_new_assignment(
        self, service_id: str, role_id: str, person_id: str
    ) -> ValidationResult:
        state = self.store.load_all()
        return self._validate_slot_for_person(state, service_id, role_id, person_id)

    def unassign(
        self, assignment_id: str, changed_by: str, reason: str = ""
    ) -> ValidationResult:
        state = self.store.load_all()
        validation = ValidationResult()
        idx = -1
        for i, row in enumerate(state["assignments"]):
            if row.get("assignment_id") == assignment_id:
                idx = i
                break

        if idx == -1:
            validation.hard_blocks.append("Assignment not found.")
            return validation

        row = state["assignments"].pop(idx)
        self._append_change_log(
            state=state,
            action_type="unassign",
            changed_by=changed_by,
            service_id=row.get("service_id", ""),
            quarter_key=row.get("quarter_key", ""),
            before=dict(row),
            after=None,
            reason=reason,
            affected_sync_batch_id=row.get("baseline_sync_batch_id", ""),
        )
        self._persist_state(state)
        return validation

    def validate_move(
        self,
        assignment_id: str,
        target_service_id: str,
        target_role_id: str,
    ) -> ValidationResult:
        state = self.store.load_all()
        result = ValidationResult()

        assignment = self._find_by_id(state["assignments"], "assignment_id", assignment_id)
        if assignment is None:
            result.hard_blocks.append("Source assignment does not exist.")
            return result

        role = self._find_by_id(state["roles"], "role_id", target_role_id)
        if role is None or not role.get("active", True):
            result.hard_blocks.append("Target role is inactive or missing.")

        service = self._find_by_id(state["services"], "service_id", target_service_id)
        if service is None:
            result.hard_blocks.append("Target service does not exist.")
        elif service.get("quarter_key") != assignment.get("quarter_key"):
            result.hard_blocks.append("Cross-quarter move is not allowed.")

        same_slot_count = sum(
            1
            for row in state["assignments"]
            if row["service_id"] == target_service_id
            and row["role_id"] == target_role_id
            and row["assignment_id"] != assignment_id
        )
        max_people = role.get("max_people", 1) if role else 1
        if same_slot_count >= max_people:
            result.hard_blocks.append("Target role has reached max capacity.")

        duplicate_same_role = any(
            row["service_id"] == target_service_id
            and row["role_id"] == target_role_id
            and row["person_id"] == assignment["person_id"]
            and row["assignment_id"] != assignment_id
            for row in state["assignments"]
        )
        if duplicate_same_role:
            result.hard_blocks.append("Person is already assigned to this role for this service.")

        availability = self._find_availability(
            state["availability"], target_service_id, assignment["person_id"]
        )
        if availability and availability.get("status") == "unavailable":
            result.warnings.append("Person is unavailable for target Sunday.")

        if role and role["role_id"] not in self._eligible_roles_for_person(
            state["people"], assignment["person_id"]
        ):
            result.warnings.append("Person role eligibility does not include target role.")

        return result

    def move_assignment(
        self,
        assignment_id: str,
        target_service_id: str,
        target_role_id: str,
        changed_by: str,
        override_reason: str = "",
    ) -> ValidationResult:
        validation = self.validate_move(assignment_id, target_service_id, target_role_id)
        if not validation.can_commit:
            return validation

        state = self.store.load_all()
        assignment = self._find_by_id(state["assignments"], "assignment_id", assignment_id)
        if assignment is None:
            validation.hard_blocks.append("Assignment disappeared before commit.")
            return validation

        before = dict(assignment)
        assignment["service_id"] = target_service_id
        assignment["role_id"] = target_role_id
        assignment["source"] = "manual"
        assignment["override_reason"] = override_reason
        assignment["updated_at"] = datetime.utcnow().isoformat()

        availability = self._find_availability(state["availability"], target_service_id, assignment["person_id"])
        assignment["availability_conflict"] = (
            "assigned_while_unavailable"
            if availability and availability.get("status") == "unavailable"
            else "none"
        )

        self._append_change_log(
            state=state,
            action_type="move",
            changed_by=changed_by,
            service_id=target_service_id,
            quarter_key=assignment["quarter_key"],
            before=before,
            after=dict(assignment),
            reason=override_reason,
            affected_sync_batch_id=assignment.get("baseline_sync_batch_id", ""),
        )

        self._persist_state(state)
        return validation

    def validate_swap(self, first_assignment_id: str, second_assignment_id: str) -> ValidationResult:
        state = self.store.load_all()
        result = ValidationResult()

        first = self._find_by_id(state["assignments"], "assignment_id", first_assignment_id)
        second = self._find_by_id(state["assignments"], "assignment_id", second_assignment_id)

        if first is None or second is None:
            result.hard_blocks.append("One or both assignments are missing.")
            return result

        if first["quarter_key"] != second["quarter_key"]:
            result.hard_blocks.append("Cannot swap across different quarters.")
            return result

        if first["assignment_id"] == second["assignment_id"]:
            result.hard_blocks.append("Cannot swap the same assignment.")
            return result

        duplicate_after_swap = any(
            row["assignment_id"] not in {first_assignment_id, second_assignment_id}
            and (
                (row["service_id"] == second["service_id"] and row["role_id"] == second["role_id"] and row["person_id"] == first["person_id"])
                or (row["service_id"] == first["service_id"] and row["role_id"] == first["role_id"] and row["person_id"] == second["person_id"])
            )
            for row in state["assignments"]
        )
        if duplicate_after_swap:
            result.hard_blocks.append("Swap would create duplicate person-role assignment.")
            return result

        first_unavailable = self._find_availability(
            state["availability"], second["service_id"], first["person_id"]
        )
        second_unavailable = self._find_availability(
            state["availability"], first["service_id"], second["person_id"]
        )

        if first_unavailable and first_unavailable.get("status") == "unavailable":
            result.warnings.append("First person is unavailable for swapped service.")
        if second_unavailable and second_unavailable.get("status") == "unavailable":
            result.warnings.append("Second person is unavailable for swapped service.")

        return result

    def swap_assignments(
        self,
        first_assignment_id: str,
        second_assignment_id: str,
        changed_by: str,
        override_reason: str = "",
    ) -> ValidationResult:
        validation = self.validate_swap(first_assignment_id, second_assignment_id)
        if not validation.can_commit:
            return validation

        state = self.store.load_all()
        first = self._find_by_id(state["assignments"], "assignment_id", first_assignment_id)
        second = self._find_by_id(state["assignments"], "assignment_id", second_assignment_id)

        if first is None or second is None:
            validation.hard_blocks.append("Assignment disappeared before commit.")
            return validation

        before = [dict(first), dict(second)]

        first_service, first_role = first["service_id"], first["role_id"]
        second_service, second_role = second["service_id"], second["role_id"]

        first["service_id"], first["role_id"] = second_service, second_role
        second["service_id"], second["role_id"] = first_service, first_role

        now = datetime.utcnow().isoformat()
        for row in (first, second):
            row["source"] = "swapped"
            row["override_reason"] = override_reason
            row["updated_at"] = now

            availability = self._find_availability(state["availability"], row["service_id"], row["person_id"])
            row["availability_conflict"] = (
                "assigned_while_unavailable"
                if availability and availability.get("status") == "unavailable"
                else "none"
            )

        self._append_change_log(
            state=state,
            action_type="swap",
            changed_by=changed_by,
            service_id=first["service_id"],
            quarter_key=first["quarter_key"],
            before=before,
            after=[dict(first), dict(second)],
            reason=override_reason,
            affected_sync_batch_id=first.get("baseline_sync_batch_id", ""),
        )

        self._persist_state(state)
        return validation

    def _persist_state(self, state: dict[str, Any]) -> None:
        try:
            self.store.write_all(state)
        except IntegrityError as exc:
            raise RuntimeError(str(exc)) from exc

    @staticmethod
    def _find_by_id(rows: list[dict[str, Any]], field: str, value: str) -> dict[str, Any] | None:
        for row in rows:
            if row.get(field) == value:
                return row
        return None

    @staticmethod
    def _find_availability(
        rows: list[dict[str, Any]], service_id: str, person_id: str
    ) -> dict[str, Any] | None:
        for row in rows:
            if row.get("service_id") == service_id and row.get("person_id") == person_id:
                return row
        return None

    @staticmethod
    def _eligible_roles_for_person(people: list[dict[str, Any]], person_id: str) -> list[str]:
        for person in people:
            if person.get("person_id") == person_id:
                return person.get("role_eligibility", [])
        return []

    def _validate_slot_for_person(
        self, state: dict[str, Any], service_id: str, role_id: str, person_id: str
    ) -> ValidationResult:
        result = ValidationResult()

        role = self._find_by_id(state["roles"], "role_id", role_id)
        if role is None or not role.get("active", True):
            result.hard_blocks.append("Target role is inactive or missing.")
            return result

        service = self._find_by_id(state["services"], "service_id", service_id)
        if service is None:
            result.hard_blocks.append("Target service does not exist.")
            return result

        person = self._find_by_id(state["people"], "person_id", person_id)
        if person is None:
            result.hard_blocks.append("Person does not exist.")
            return result

        max_people = role.get("max_people", 1)
        current_count = sum(
            1
            for row in state["assignments"]
            if row.get("service_id") == service_id and row.get("role_id") == role_id
        )
        if current_count >= max_people:
            result.hard_blocks.append("Target role has reached max capacity.")

        duplicate = any(
            row.get("service_id") == service_id
            and row.get("role_id") == role_id
            and row.get("person_id") == person_id
            for row in state["assignments"]
        )
        if duplicate:
            result.hard_blocks.append("Person is already assigned to this role for this service.")

        if role_id not in person.get("role_eligibility", []):
            result.warnings.append("Person role eligibility does not include target role.")

        availability = self._find_availability(state["availability"], service_id, person_id)
        if availability and availability.get("status") == "unavailable":
            result.warnings.append("Person is unavailable for target Sunday.")

        return result

    @staticmethod
    def _next_assignment_id(assignments: list[dict[str, Any]]) -> str:
        highest = 0
        for row in assignments:
            token = row.get("assignment_id", "")
            if token.startswith("assignment_"):
                try:
                    highest = max(highest, int(token.split("_")[1]))
                except ValueError:
                    continue
        return f"assignment_{highest + 1:05d}"

    @staticmethod
    def _next_change_id(changes: list[dict[str, Any]]) -> str:
        highest = 0
        for row in changes:
            token = row.get("change_id", "")
            if token.startswith("change_"):
                try:
                    highest = max(highest, int(token.split("_")[1]))
                except ValueError:
                    continue
        return f"change_{highest + 1:05d}"

    def _append_change_log(
        self,
        state: dict[str, Any],
        action_type: str,
        changed_by: str,
        service_id: str,
        quarter_key: str,
        before: dict[str, Any] | list[dict[str, Any]],
        after: dict[str, Any] | list[dict[str, Any]],
        reason: str,
        affected_sync_batch_id: str,
    ) -> None:
        changes = state["assignment_change_log"]
        changes.append(
            {
                "change_id": self._next_change_id(changes),
                "changed_at": datetime.utcnow().isoformat(),
                "changed_by": changed_by,
                "service_id": service_id,
                "quarter_key": quarter_key,
                "action_type": action_type,
                "before_assignment": before,
                "after_assignment": after,
                "reason": reason,
                "affected_sync_batch_id": affected_sync_batch_id,
            }
        )
