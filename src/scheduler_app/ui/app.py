from __future__ import annotations

from datetime import datetime

import customtkinter as ctk

from scheduler_app.services.bootstrap import BootstrapService
from scheduler_app.services.demo_seed import seed_demo_data
from scheduler_app.services.quarter import QuarterService
from scheduler_app.services.roster import RosterService, ValidationResult
from scheduler_app.storage import JSONDataStore


class SchedulerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        self.title("CBCM RC Praise Team Scheduler")
        self.geometry("1400x860")

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.store = JSONDataStore()
        self.quarter_service = QuarterService()
        self.roster_service = RosterService(self.store)
        self.bootstrap_service = BootstrapService(self.store, self.quarter_service)

        prev_key, current_key, next_key = self.quarter_service.previous_current_next()
        self.quarter_values = [prev_key, current_key, next_key]

        self.selected_quarter = ctk.StringVar(value=current_key)
        self.selected_assignment_id = ctk.StringVar(value="")
        self.swap_armed = False

        self.target_service_var = ctk.StringVar(value="")
        self.target_role_var = ctk.StringVar(value="")
        self.target_person_var = ctk.StringVar(value="")

        self.service_values: list[str] = []
        self.role_values: list[str] = []
        self.person_values: list[str] = []
        self.role_labels: dict[str, str] = {}
        self.role_id_by_label: dict[str, str] = {}
        self.service_labels: dict[str, str] = {}
        self.service_id_by_label: dict[str, str] = {}
        self.people_labels: dict[str, str] = {}
        self.person_id_by_label: dict[str, str] = {}
        self.slot_frames: dict[tuple[str, str], ctk.CTkFrame] = {}
        self.assignment_buttons: dict[str, ctk.CTkButton] = {}
        self.assignment_slots: dict[str, tuple[str, str]] = {}

        self.drag_source_assignment_id: str | None = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_moved = False
        self.drag_hover_slot: tuple[str, str] | None = None
        self.drag_hover_assignment_id: str | None = None
        self.drag_highlight_slot: tuple[str, str] | None = None

        self._build_layout()
        self.refresh_board()

    def _build_layout(self) -> None:
        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=12, pady=(12, 8))

        ctk.CTkLabel(header, text="Quarter").pack(side="left", padx=(8, 6), pady=8)
        self.quarter_menu = ctk.CTkOptionMenu(
            header,
            variable=self.selected_quarter,
            values=self.quarter_values,
            command=lambda _: self.refresh_board(),
        )
        self.quarter_menu.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(header, text="Create Quarter Sundays", command=self.create_quarter).pack(
            side="left", padx=6, pady=8
        )
        ctk.CTkButton(header, text="Seed Demo Data", command=self.seed_demo).pack(
            side="left", padx=6, pady=8
        )
        ctk.CTkButton(header, text="Refresh", command=self.refresh_board).pack(
            side="left", padx=6, pady=8
        )

        self.status_label = ctk.CTkLabel(header, text="Ready")
        self.status_label.pack(side="right", padx=8, pady=8)

        body = ctk.CTkFrame(self)
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.board_frame = ctk.CTkScrollableFrame(body)
        self.board_frame.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=8)

        side = ctk.CTkFrame(body, width=340)
        side.pack(side="right", fill="y", padx=(8, 0), pady=8)
        side.pack_propagate(False)

        ctk.CTkLabel(side, text="Interaction Panel", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=10, pady=(10, 6)
        )

        self.selected_assignment_label = ctk.CTkLabel(
            side,
            text="Selected assignment: (none)",
            justify="left",
            wraplength=300,
        )
        self.selected_assignment_label.pack(anchor="w", padx=10, pady=(0, 10))

        ctk.CTkLabel(side, text="Target Service").pack(anchor="w", padx=10)
        self.target_service_menu = ctk.CTkOptionMenu(
            side,
            variable=self.target_service_var,
            values=[""],
        )
        self.target_service_menu.pack(fill="x", padx=10, pady=(4, 10))

        ctk.CTkLabel(side, text="Target Role").pack(anchor="w", padx=10)
        self.target_role_menu = ctk.CTkOptionMenu(
            side,
            variable=self.target_role_var,
            values=[""],
        )
        self.target_role_menu.pack(fill="x", padx=10, pady=(4, 10))

        ctk.CTkLabel(side, text="Person for Assign").pack(anchor="w", padx=10)
        self.target_person_menu = ctk.CTkOptionMenu(
            side,
            variable=self.target_person_var,
            values=[""],
        )
        self.target_person_menu.pack(fill="x", padx=10, pady=(4, 10))

        ctk.CTkButton(side, text="Assign To Target Slot", command=self.assign_to_slot).pack(
            fill="x", padx=10, pady=(2, 6)
        )
        ctk.CTkButton(side, text="Move Selected", command=self.move_selected).pack(
            fill="x", padx=10, pady=6
        )
        ctk.CTkButton(side, text="Swap: Click Another Assignment", command=self.arm_swap).pack(
            fill="x", padx=10, pady=6
        )
        ctk.CTkButton(side, text="Unassign Selected", command=self.unassign_selected).pack(
            fill="x", padx=10, pady=6
        )
        ctk.CTkButton(side, text="Clear Selection", command=self.clear_selection).pack(
            fill="x", padx=10, pady=6
        )

        ctk.CTkLabel(side, text="Logs").pack(anchor="w", padx=10, pady=(16, 4))
        self.log_box = ctk.CTkTextbox(side, height=260, wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def refresh_board(self) -> None:
        quarter_key = self.selected_quarter.get()
        roles = self.roster_service.list_roles()
        services = self.roster_service.list_services(quarter_key)
        people = self.roster_service.list_people()
        assignments = self.roster_service.list_assignments(quarter_key)

        self.role_values = [row["role_id"] for row in roles]
        self.role_labels = {
            row["role_id"]: (row.get("role_name_zh") or row.get("role_name")) for row in roles
        }
        self.role_id_by_label = {v: k for k, v in self.role_labels.items()}

        self.service_values = [row["service_id"] for row in services]
        self.service_labels = {
            row["service_id"]: row.get("service_date", row["service_id"]) for row in services
        }
        self.service_id_by_label = {v: k for k, v in self.service_labels.items()}

        self.person_values = [row["person_id"] for row in people]
        self.people_labels = {
            row["person_id"]: row.get("display_name", row["person_id"])
            for row in people
        }
        self.person_id_by_label = {v: k for k, v in self.people_labels.items()}

        service_display_values = [self.service_labels[sid] for sid in self.service_values]
        role_display_values = [self.role_labels[rid] for rid in self.role_values]
        person_display_values = [self.people_labels[pid] for pid in self.person_values]

        if service_display_values and self.target_service_var.get() not in service_display_values:
            self.target_service_var.set(service_display_values[0])
        if role_display_values and self.target_role_var.get() not in role_display_values:
            self.target_role_var.set(role_display_values[0])
        if person_display_values and self.target_person_var.get() not in person_display_values:
            self.target_person_var.set(person_display_values[0])

        self.target_service_menu.configure(values=service_display_values or [""])
        self.target_role_menu.configure(values=role_display_values or [""])
        self.target_person_menu.configure(values=person_display_values or [""])

        for widget in self.board_frame.winfo_children():
            widget.destroy()

        self._render_board_header(roles)
        self._render_board_rows(services, roles, assignments)

        self._append_log(
            f"[{datetime.now().strftime('%H:%M:%S')}] Loaded quarter {quarter_key} with "
            f"{len(services)} services and {len(assignments)} assignments"
        )

    def _render_board_header(self, roles: list[dict]) -> None:
        header_color = "#f4d35e"
        body_color = "#efefef"

        ctk.CTkLabel(
            self.board_frame,
            text="日期",
            fg_color=header_color,
            corner_radius=6,
            width=120,
            anchor="center",
        ).grid(row=0, column=0, padx=4, pady=4, sticky="nsew")

        ctk.CTkLabel(
            self.board_frame,
            text="詩歌",
            fg_color=header_color,
            corner_radius=6,
            width=260,
            anchor="center",
        ).grid(row=0, column=1, padx=4, pady=4, sticky="nsew")

        for idx, role in enumerate(roles, start=2):
            label = role.get("role_name_zh") or role.get("role_name")
            ctk.CTkLabel(
                self.board_frame,
                text=label,
                fg_color=header_color,
                corner_radius=6,
                width=170,
                anchor="center",
            ).grid(row=0, column=idx, padx=4, pady=4, sticky="nsew")

        self.board_frame.grid_columnconfigure(1, weight=1)
        for idx in range(2, len(roles) + 2):
            self.board_frame.grid_columnconfigure(idx, weight=1)

        self._board_body_color = body_color

    def _render_board_rows(
        self,
        services: list[dict],
        roles: list[dict],
        assignments: list[dict],
    ) -> None:
        self.slot_frames = {}
        self.assignment_buttons = {}
        self.assignment_slots = {}

        assignment_map: dict[tuple[str, str], list[dict]] = {}
        for row in assignments:
            key = (row["service_id"], row["role_id"])
            assignment_map.setdefault(key, []).append(row)

        for row_index, service in enumerate(services, start=1):
            service_id = service["service_id"]
            date_text = service.get("service_date", "")
            songs_text = self._songs_text(service)

            ctk.CTkLabel(
                self.board_frame,
                text=date_text,
                fg_color=self._board_body_color,
                corner_radius=6,
                anchor="center",
                width=120,
            ).grid(row=row_index, column=0, padx=4, pady=3, sticky="nsew")

            ctk.CTkLabel(
                self.board_frame,
                text=songs_text,
                fg_color=self._board_body_color,
                corner_radius=6,
                anchor="w",
                justify="left",
                width=260,
                wraplength=240,
            ).grid(row=row_index, column=1, padx=4, pady=3, sticky="nsew")

            for col_index, role in enumerate(roles, start=2):
                role_id = role["role_id"]
                cell_frame = ctk.CTkFrame(self.board_frame, fg_color=self._board_body_color)
                cell_frame.grid(row=row_index, column=col_index, padx=4, pady=3, sticky="nsew")
                self.slot_frames[(service_id, role_id)] = cell_frame
                cell_frame.bind(
                    "<Enter>",
                    lambda _e, sid=service_id, rid=role_id: self._on_slot_enter(sid, rid),
                )
                cell_frame.bind("<Leave>", lambda _e: self._on_slot_leave())

                slot_rows = assignment_map.get((service_id, role_id), [])
                if not slot_rows:
                    ctk.CTkLabel(cell_frame, text="-", text_color="#666666").pack(
                        fill="x", padx=4, pady=(4, 2)
                    )

                for assignment in slot_rows:
                    display = self.people_labels.get(
                        assignment.get("person_id", ""), assignment.get("person_id", "")
                    )
                    if assignment.get("availability_conflict") == "assigned_while_unavailable":
                        display = f"{display} (!)"
                    btn = ctk.CTkButton(
                        cell_frame,
                        text=display,
                        fg_color="#2f6ea3",
                        hover_color="#255a85",
                    )
                    btn.pack(fill="x", padx=4, pady=2)
                    assignment_id = assignment["assignment_id"]
                    self.assignment_buttons[assignment_id] = btn
                    self.assignment_slots[assignment_id] = (service_id, role_id)
                    btn.bind(
                        "<ButtonPress-1>",
                        lambda event, aid=assignment_id: self._on_card_press(event, aid),
                    )
                    btn.bind(
                        "<B1-Motion>",
                        lambda event, aid=assignment_id: self._on_card_motion(event, aid),
                    )
                    btn.bind(
                        "<ButtonRelease-1>",
                        lambda event, aid=assignment_id: self._on_card_release(event, aid),
                    )
                    btn.bind(
                        "<Enter>",
                        lambda _e, aid=assignment_id, sid=service_id, rid=role_id: self._on_assignment_enter(
                            aid, sid, rid
                        ),
                    )
                    btn.bind("<Leave>", lambda _e: self._on_assignment_leave())

                ctk.CTkButton(
                    cell_frame,
                    text="+ Assign",
                    height=24,
                    fg_color="#5f5f5f",
                    hover_color="#4a4a4a",
                    command=lambda sid=service_id, rid=role_id: self.set_target_slot(sid, rid),
                ).pack(fill="x", padx=4, pady=(2, 4))

    @staticmethod
    def _songs_text(service: dict) -> str:
        song_items = service.get("song_items", [])
        if not song_items:
            return ""
        ordered = sorted(song_items, key=lambda row: row.get("order_index", 0))
        return "\n".join(row.get("title", "") for row in ordered)

    def set_target_slot(self, service_id: str, role_id: str) -> None:
        self.target_service_var.set(self.service_labels.get(service_id, service_id))
        self.target_role_var.set(self.role_labels.get(role_id, role_id))
        self._set_status(f"Target slot set: {self.service_labels.get(service_id, service_id)} / {self.role_labels.get(role_id, role_id)}")

    def _on_card_press(self, event, assignment_id: str) -> None:
        self.drag_source_assignment_id = assignment_id
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.drag_moved = False
        self.drag_hover_slot = self.assignment_slots.get(assignment_id)
        self.drag_hover_assignment_id = assignment_id

    def _on_card_motion(self, event, assignment_id: str) -> None:
        if self.drag_source_assignment_id != assignment_id:
            return

        if abs(event.x_root - self.drag_start_x) + abs(event.y_root - self.drag_start_y) > 8:
            if not self.drag_moved:
                self.drag_moved = True
                self._set_status("Dragging card: drop on a role cell to move or on another card to swap")

    def _on_card_release(self, event, assignment_id: str) -> None:
        if self.drag_source_assignment_id != assignment_id:
            return

        if not self.drag_moved:
            self.on_assignment_click(assignment_id)
            self._reset_drag_state()
            return

        widget = self.winfo_containing(event.x_root, event.y_root)
        drop_assignment_id, drop_slot = self._resolve_drop_target(widget)

        source_id = self.drag_source_assignment_id
        self._reset_drag_state()
        if not source_id:
            return

        if drop_assignment_id and drop_assignment_id != source_id:
            self._perform_swap(source_id, drop_assignment_id)
            return

        if drop_slot:
            source_slot = self.assignment_slots.get(source_id)
            if source_slot and source_slot == drop_slot:
                self._set_status("Drag ended on same slot; no changes made")
                return
            self._perform_drag_move(source_id, drop_slot[0], drop_slot[1])
            return

        self._set_status("Drop target not valid; no changes made")

    def _on_slot_enter(self, service_id: str, role_id: str) -> None:
        self.drag_hover_slot = (service_id, role_id)
        self._set_slot_highlight((service_id, role_id))

    def _on_slot_leave(self) -> None:
        self.drag_hover_slot = None
        self._set_slot_highlight(None)

    def _on_assignment_enter(self, assignment_id: str, service_id: str, role_id: str) -> None:
        self.drag_hover_assignment_id = assignment_id
        self._on_slot_enter(service_id, role_id)

    def _on_assignment_leave(self) -> None:
        self.drag_hover_assignment_id = None

    def _resolve_drop_target(self, widget) -> tuple[str | None, tuple[str, str] | None]:
        current = widget
        while current is not None:
            for assignment_id, btn in self.assignment_buttons.items():
                if current == btn:
                    return assignment_id, self.assignment_slots.get(assignment_id)

            for slot, frame in self.slot_frames.items():
                if current == frame:
                    return None, slot

            current = getattr(current, "master", None)

        return self.drag_hover_assignment_id, self.drag_hover_slot

    def _set_slot_highlight(self, slot: tuple[str, str] | None) -> None:
        if self.drag_highlight_slot and self.drag_highlight_slot in self.slot_frames:
            self.slot_frames[self.drag_highlight_slot].configure(border_width=0)

        self.drag_highlight_slot = slot
        if slot and slot in self.slot_frames:
            self.slot_frames[slot].configure(border_width=2, border_color="#1d8f3a")

    def _reset_drag_state(self) -> None:
        self.drag_source_assignment_id = None
        self.drag_moved = False
        self.drag_hover_slot = None
        self.drag_hover_assignment_id = None
        self._set_slot_highlight(None)

    def _perform_drag_move(self, assignment_id: str, service_id: str, role_id: str) -> None:
        reason = ""
        preview = self.roster_service.validate_move(assignment_id, service_id, role_id)
        if preview.hard_blocks:
            self._handle_result("Move", preview)
            return

        if preview.warnings:
            reason = self._ask_override_reason("Drag Move With Warnings", preview.warnings)
            if reason is None:
                self._set_status("Move cancelled")
                return

        result = self.roster_service.move_assignment(
            assignment_id=assignment_id,
            target_service_id=service_id,
            target_role_id=role_id,
            changed_by="ui_user",
            override_reason=reason,
        )
        self._handle_result("Move", result)

    def on_assignment_click(self, assignment_id: str) -> None:
        selected = self.selected_assignment_id.get().strip()
        if self.swap_armed and selected and selected != assignment_id:
            self._perform_swap(selected, assignment_id)
            return

        self.selected_assignment_id.set(assignment_id)
        assignment = self.roster_service.get_assignment(assignment_id)
        if assignment:
            svc_id = assignment.get("service_id", "")
            rol_id = assignment.get("role_id", "")
            self.target_service_var.set(self.service_labels.get(svc_id, svc_id))
            self.target_role_var.set(self.role_labels.get(rol_id, rol_id))
            label = self.people_labels.get(assignment.get("person_id", ""), assignment.get("person_id", ""))
            self.selected_assignment_label.configure(
                text=(
                    f"Selected assignment: {assignment_id}\n"
                    f"Person: {label}\n"
                    f"Service: {assignment.get('service_id', '')}\n"
                    f"Role: {self.role_labels.get(assignment.get('role_id', ''), assignment.get('role_id', ''))}"
                )
            )
            self._set_status("Assignment selected")

    def create_quarter(self) -> None:
        quarter_key = self.selected_quarter.get()
        created = self.bootstrap_service.ensure_quarter_services(quarter_key)
        self._set_status(f"Created {created} service rows for {quarter_key}")
        self.refresh_board()

    def seed_demo(self) -> None:
        quarter_key = self.selected_quarter.get()
        message = seed_demo_data(self.store, self.quarter_service, quarter_key)
        self._set_status(message)
        self.refresh_board()

    def assign_to_slot(self) -> None:
        quarter_key = self.selected_quarter.get()
        service_id = self.service_id_by_label.get(self.target_service_var.get().strip(), self.target_service_var.get().strip())
        role_id = self.role_id_by_label.get(self.target_role_var.get().strip(), self.target_role_var.get().strip())
        person_id = self.person_id_by_label.get(self.target_person_var.get().strip(), self.target_person_var.get().strip())
        if not service_id or not role_id or not person_id:
            self._set_status("Assign blocked: target service, role, and person are required")
            return

        preview = self.roster_service.validate_new_assignment(service_id, role_id, person_id)
        reason = ""
        if preview.warnings:
            reason = self._ask_override_reason(
                "Assign With Warnings",
                preview.warnings,
            )
            if reason is None:
                self._set_status("Assign cancelled")
                return

        result = self.roster_service.create_assignment(
            quarter_key=quarter_key,
            service_id=service_id,
            role_id=role_id,
            person_id=person_id,
            changed_by="ui_user",
            override_reason=reason,
        )
        self._handle_result("Assign", result)

    def move_selected(self) -> None:
        assignment_id = self.selected_assignment_id.get().strip()
        if not assignment_id:
            self._set_status("Move blocked: select an assignment first")
            return

        target_service = self.service_id_by_label.get(self.target_service_var.get().strip(), self.target_service_var.get().strip())
        target_role = self.role_id_by_label.get(self.target_role_var.get().strip(), self.target_role_var.get().strip())
        reason = ""

        preview = self.roster_service.validate_move(assignment_id, target_service, target_role)
        if preview.warnings:
            reason = self._ask_override_reason("Move With Warnings", preview.warnings)
            if reason is None:
                self._set_status("Move cancelled")
                return

        result = self.roster_service.move_assignment(
            assignment_id=assignment_id,
            target_service_id=target_service,
            target_role_id=target_role,
            changed_by="ui_user",
            override_reason=reason,
        )
        self._handle_result("Move", result)

    def arm_swap(self) -> None:
        assignment_id = self.selected_assignment_id.get().strip()
        if not assignment_id:
            self._set_status("Swap blocked: select an assignment first")
            return
        self.swap_armed = True
        self._set_status("Swap armed: click another assignment to complete swap")

    def _perform_swap(self, first_assignment_id: str, second_assignment_id: str) -> None:
        reason = ""
        preview = self.roster_service.validate_swap(first_assignment_id, second_assignment_id)
        if preview.warnings:
            reason = self._ask_override_reason("Swap With Warnings", preview.warnings)
            if reason is None:
                self.swap_armed = False
                self._set_status("Swap cancelled")
                return

        result = self.roster_service.swap_assignments(
            first_assignment_id=first_assignment_id,
            second_assignment_id=second_assignment_id,
            changed_by="ui_user",
            override_reason=reason,
        )
        self.swap_armed = False
        self._handle_result("Swap", result)

    def unassign_selected(self) -> None:
        assignment_id = self.selected_assignment_id.get().strip()
        if not assignment_id:
            self._set_status("Unassign blocked: select an assignment first")
            return

        result = self.roster_service.unassign(
            assignment_id=assignment_id,
            changed_by="ui_user",
            reason="Manual unassign from board",
        )
        self._handle_result("Unassign", result)

    def clear_selection(self) -> None:
        self.selected_assignment_id.set("")
        self.swap_armed = False
        self.selected_assignment_label.configure(text="Selected assignment: (none)")
        self._set_status("Selection cleared")

    def _handle_result(self, operation: str, result: ValidationResult) -> None:
        if result.hard_blocks:
            self._set_status(f"{operation} blocked: {'; '.join(result.hard_blocks)}")
            return

        warning_text = f" with warnings: {'; '.join(result.warnings)}" if result.warnings else ""
        self._set_status(f"{operation} completed{warning_text}")
        self.refresh_board()

    def _ask_override_reason(self, title: str, warnings: list[str]) -> str | None:
        warning_text = "\n".join(f"- {item}" for item in warnings)
        dialog = ctk.CTkInputDialog(
            text=(
                f"{title}\n\n"
                f"Warnings:\n{warning_text}\n\n"
                "Enter override reason to continue (leave blank to continue without reason):"
            ),
            title=title,
        )
        value = dialog.get_input()
        if value is None:
            return None
        return value.strip()

    def _set_status(self, message: str) -> None:
        self.status_label.configure(text=message)
        self._append_log(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    def _append_log(self, message: str) -> None:
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
