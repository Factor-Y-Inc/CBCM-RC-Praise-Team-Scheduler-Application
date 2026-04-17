from __future__ import annotations

from datetime import datetime

from scheduler_app.services.quarter import QuarterService
from scheduler_app.storage import JSONDataStore


ROLE_SEED = [
    ("role_worship_lead", "Worship Lead", "領詩", 1),
    ("role_piano", "Piano", "司琴", 2),
    ("role_praise_team", "Praise Team", "讚美隊", 3),
    ("role_band", "Keyboard/Guitar/Bass/Drums", "電子琴/結他/低音結他/鼓", 4),
    ("role_sound", "Audio", "音響", 5),
    ("role_stream", "Livestreaming Operator", "Livestreaming Operator", 6),
    ("role_ppt_creator", "PPT Creator", "PPT Creator", 7),
    ("role_ppt_operator", "PPT Operator", "PPT Operator", 8),
]


def seed_demo_data(store: JSONDataStore, quarter_service: QuarterService, quarter_key: str) -> str:
    state = store.load_all()

    if not state["roles"]:
        state["roles"] = []
        for role_id, role_name, role_name_zh, column_order in ROLE_SEED:
            state["roles"].append(
                {
                    "role_id": role_id,
                    "role_name": role_name,
                    "role_name_zh": role_name_zh,
                    "category": "worship",
                    "min_people": 1,
                    "max_people": 2 if role_id in {"role_praise_team", "role_band"} else 1,
                    "column_order": column_order,
                    "active": True,
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat(),
                }
            )

    if not state["people"]:
        people = []
        for idx in range(1, 13):
            person_id = f"person_{idx:05d}"
            people.append(
                {
                    "person_id": person_id,
                    "display_name": f"Person {idx}",
                    "chinese_name": f"組員{idx}",
                    "email": f"person{idx}@abc.com",
                    "status": "active",
                    "default_team_ids": [],
                    "role_eligibility": [role[0] for role in ROLE_SEED if (idx + role[3]) % 3 != 0],
                    "preferred_service_types": ["sunday"],
                    "notes": "",
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat(),
                }
            )
        state["people"] = people

    sundays = quarter_service.sunday_dates_for_quarter(quarter_key)
    if not sundays:
        store.write_all(state)
        return "No Sundays found for quarter"

    first_service_id = None
    second_service_id = None

    existing_services = {row["service_date"]: row for row in state["services"]}
    for sunday in sundays[:2]:
        date_iso = sunday.isoformat()
        row = existing_services.get(date_iso)
        if not row:
            row = {
                "service_id": f"service_demo_{date_iso.replace('-', '')}",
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
            state["services"].append(row)

        if first_service_id is None:
            first_service_id = row["service_id"]
        elif second_service_id is None:
            second_service_id = row["service_id"]

    if first_service_id and second_service_id:
        if not state["availability"]:
            availability_rows = []
            counter = 1
            for service in state["services"]:
                if service.get("quarter_key") != quarter_key:
                    continue
                for person in state["people"]:
                    unavailable = (counter % 7 == 0)
                    availability_rows.append(
                        {
                            "availability_id": f"availability_{counter:05d}",
                            "service_id": service["service_id"],
                            "quarter_key": quarter_key,
                            "person_id": person["person_id"],
                            "status": "unavailable" if unavailable else "available",
                            "source": "calendar_sync",
                            "sync_batch_id": "sync_00001",
                            "reasons": "Calendar busy" if unavailable else "",
                            "updated_at": datetime.utcnow().isoformat(),
                        }
                    )
                    counter += 1
            state["availability"] = availability_rows

        if not state["assignments"]:
            assignments = []
            assignment_counter = 1
            people = state["people"]
            roles = [row[0] for row in ROLE_SEED]
            service_rows = [
                row for row in state["services"] if row.get("quarter_key") == quarter_key
            ][:6]

            for service_idx, service in enumerate(service_rows):
                for role_idx, role_id in enumerate(roles):
                    person = people[(service_idx + role_idx) % len(people)]
                    assignments.append(
                        {
                            "assignment_id": f"assignment_{assignment_counter:05d}",
                            "service_id": service["service_id"],
                            "quarter_key": quarter_key,
                            "role_id": role_id,
                            "person_id": person["person_id"],
                            "position_index": 0,
                            "source": "manual",
                            "baseline_sync_batch_id": "sync_00001",
                            "override_reason": "",
                            "availability_conflict": "none",
                            "notes": "",
                            "created_at": datetime.utcnow().isoformat(),
                            "updated_at": datetime.utcnow().isoformat(),
                        }
                    )
                    assignment_counter += 1
            state["assignments"] = assignments

    store.write_all(state)
    return "Demo data seeded"
