from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Sequence


_VALID_DAYS = {
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}


class ValidationError(ValueError):
    """Raised when incoming data fails validation rules."""


class CompanionCategory(str, Enum):
    SOCIALIZER = "socializer"
    ACTIVITY_PARTNER = "activity_partner"
    SUPPORTIVE_LISTENER = "supportive_listener"
    GUIDE = "guide"


@dataclass(frozen=True)
class AvailabilitySlot:
    day_of_week: str
    start_time: str
    end_time: str

    def __post_init__(self) -> None:
        day = self.day_of_week.lower()
        if day not in _VALID_DAYS:
            raise ValidationError("day_of_week must be a valid weekday name")
        if not (_is_valid_time(self.start_time) and _is_valid_time(self.end_time)):
            raise ValidationError("start_time and end_time must match HH:MM 24h format")
        if self.start_time >= self.end_time:
            raise ValidationError("end_time must be later than start_time")


@dataclass(frozen=True)
class Companion:
    id: int
    name: str
    headline: str
    categories: Sequence[CompanionCategory]
    interests: Sequence[str]
    hourly_rate: float
    languages: Sequence[str]
    availability: Sequence[AvailabilitySlot] = field(default_factory=list)
    bio: str = ""
    rating: float | None = None

    def __post_init__(self) -> None:
        _require_text(self.name, "name")
        _require_text(self.headline, "headline")
        _require_text(self.bio, "bio")
        if not self.categories:
            raise ValidationError("at least one category is required")
        if any(not isinstance(category, CompanionCategory) for category in self.categories):
            raise ValidationError("categories must be CompanionCategory values")
        if any(not _is_non_empty_string(item) for item in self.interests):
            raise ValidationError("interests must be non-empty strings")
        if any(not _is_non_empty_string(item) for item in self.languages):
            raise ValidationError("languages must be non-empty strings")
        if self.hourly_rate <= 0:
            raise ValidationError("hourly_rate must be positive")
        if self.rating is not None and not (0 <= self.rating <= 5):
            raise ValidationError("rating must be between 0 and 5")


class BookingStatus(str, Enum):
    REQUESTED = "requested"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Booking:
    id: int
    companion_id: int
    client_name: str
    activity_description: str
    scheduled_at: datetime
    duration_hours: float
    status: BookingStatus = BookingStatus.REQUESTED

    def __post_init__(self) -> None:
        _require_text(self.client_name, "client_name")
        _require_text(self.activity_description, "activity_description")
        if self.duration_hours <= 0:
            raise ValidationError("duration_hours must be positive")

    def update_status(self, status: BookingStatus) -> "Booking":
        return Booking(
            id=self.id,
            companion_id=self.companion_id,
            client_name=self.client_name,
            activity_description=self.activity_description,
            scheduled_at=self.scheduled_at,
            duration_hours=self.duration_hours,
            status=status,
        )


def _require_text(value: str, field_name: str) -> None:
    if not _is_non_empty_string(value):
        raise ValidationError(f"{field_name} must be a non-empty string")


def _is_non_empty_string(value: str) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _is_valid_time(value: str) -> bool:
    if len(value) != 5 or value[2] != ":":
        return False
    hours, minutes = value.split(":", 1)
    if not (hours.isdigit() and minutes.isdigit()):
        return False
    hour = int(hours)
    minute = int(minutes)
    return 0 <= hour <= 23 and 0 <= minute <= 59
