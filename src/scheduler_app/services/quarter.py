from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from scheduler_app.config import QUARTER_START_MONTH


@dataclass(frozen=True)
class QuarterInfo:
    quarter_key: str
    quarter_label: str
    start_date: date
    end_date: date


class QuarterService:
    def __init__(self, quarter_start_month: int = QUARTER_START_MONTH) -> None:
        self.quarter_start_month = quarter_start_month

    def quarter_info_for_date(self, target: date) -> QuarterInfo:
        idx = self._quarter_index(target.month)
        quarter_start_month = ((self.quarter_start_month - 1) + idx * 3) % 12 + 1

        year = target.year
        if quarter_start_month > target.month:
            year -= 1

        start = date(year, quarter_start_month, 1)
        end = self._add_months(start, 3) - timedelta(days=1)
        quarter_num = idx + 1
        label = f"Q{quarter_num}"
        quarter_key = f"{start.year}-{label}"
        return QuarterInfo(quarter_key=quarter_key, quarter_label=label, start_date=start, end_date=end)

    def quarter_for_key(self, quarter_key: str) -> QuarterInfo:
        year_part, q_part = quarter_key.split("-")
        year = int(year_part)
        quarter_num = int(q_part[1:])
        start_month = ((self.quarter_start_month - 1) + (quarter_num - 1) * 3) % 12 + 1
        start = date(year, start_month, 1)
        end = self._add_months(start, 3) - timedelta(days=1)
        return QuarterInfo(
            quarter_key=quarter_key,
            quarter_label=f"Q{quarter_num}",
            start_date=start,
            end_date=end,
        )

    def sunday_dates_for_quarter(self, quarter_key: str) -> list[date]:
        info = self.quarter_for_key(quarter_key)
        current = info.start_date

        while current.weekday() != 6:
            current += timedelta(days=1)

        sundays: list[date] = []
        while current <= info.end_date:
            sundays.append(current)
            current += timedelta(days=7)
        return sundays

    def previous_current_next(self, now: datetime | None = None) -> tuple[str, str, str]:
        now = now or datetime.utcnow()
        current = self.quarter_info_for_date(now.date())
        prev_start = self._add_months(current.start_date, -3)
        next_start = self._add_months(current.start_date, 3)
        previous = self.quarter_info_for_date(prev_start)
        upcoming = self.quarter_info_for_date(next_start)
        return previous.quarter_key, current.quarter_key, upcoming.quarter_key

    def _quarter_index(self, month: int) -> int:
        distance = (month - self.quarter_start_month) % 12
        return distance // 3

    @staticmethod
    def _add_months(source: date, months: int) -> date:
        month = source.month - 1 + months
        year = source.year + month // 12
        month = month % 12 + 1
        return date(year, month, 1)
