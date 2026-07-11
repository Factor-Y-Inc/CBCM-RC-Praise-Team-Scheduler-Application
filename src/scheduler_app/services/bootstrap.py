from __future__ import annotations

from datetime import datetime

from scheduler_app.services.quarter import QuarterService
from scheduler_app.storage import JSONDataStore


class BootstrapService:
    def __init__(self, store: JSONDataStore, quarter_service: QuarterService) -> None:
        self.store = store
        self.quarter_service = quarter_service

    def ensure_quarter_services(self, quarter_key: str) -> int:
        state = self.store.load_all()
        existing_dates = {
            row["service_date"]
            for row in state["services"]
            if row.get("quarter_key") == quarter_key
        }
        sundays = self.quarter_service.sunday_dates_for_quarter(quarter_key)

        created = 0
        for sunday in sundays:
            date_iso = sunday.isoformat()
            if date_iso in existing_dates:
                continue

            service_id = self._next_id(state["services"], "service", "service_id")
            state["services"].append(
                {
                    "service_id": service_id,
                    "service_date": date_iso,
                    "service_type": "sunday",
                    "month_key": f"{sunday.year:04d}-{sunday.month:02d}",
                    "quarter_key": quarter_key,
                    "quarter_label": quarter_key.split("-")[1],
                    "theme": "",
                    "song_items": [],
                    "notes": "",
                    "locked": False,
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat(),
                }
            )
            created += 1

        self.store.write_all(state)
        return created

    @staticmethod
    def _next_id(rows: list[dict], prefix: str, field: str) -> str:
        highest = 0
        for row in rows:
            value = row.get(field, "")
            if not value.startswith(f"{prefix}_"):
                continue
            try:
                highest = max(highest, int(value.split("_")[1]))
            except ValueError:
                continue
        return f"{prefix}_{highest + 1:05d}"
