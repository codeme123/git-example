from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Sequence

from .entities import (
    AvailabilitySlot,
    Booking,
    BookingStatus,
    Companion,
    CompanionCategory,
    ValidationError,
)
from .storage import storage


@dataclass
class CompanionInput:
    name: str
    headline: str
    categories: Sequence[str]
    interests: Sequence[str]
    hourly_rate: float
    languages: Sequence[str]
    availability: Sequence[dict]
    bio: str


@dataclass
class BookingInput:
    companion_id: int
    client_name: str
    activity_description: str
    scheduled_at: datetime
    duration_hours: float


@dataclass
class SearchFilters:
    categories: Sequence[str] | None = None
    interests: Sequence[str] | None = None
    max_rate: float | None = None


class CompanionConnectService:
    """Domain layer for registering companions and managing bookings."""

    def register_companion(self, payload: CompanionInput) -> Companion:
        categories = [self._parse_category(value) for value in payload.categories]
        availability = [self._build_slot(slot) for slot in payload.availability]
        companion = Companion(
            id=0,
            name=payload.name,
            headline=payload.headline,
            categories=tuple(categories),
            interests=tuple(value.strip() for value in payload.interests),
            hourly_rate=payload.hourly_rate,
            languages=tuple(value.strip() for value in payload.languages),
            availability=tuple(availability),
            bio=payload.bio,
        )
        return storage.add_companion(companion)

    def list_companions(self, filters: SearchFilters | None = None) -> Iterable[Companion]:
        companions = storage.list_companions()
        if not filters:
            return companions

        def matches(companion: Companion) -> bool:
            if filters.categories:
                normalized = {self._parse_category(category) for category in filters.categories}
                if not normalized.intersection(set(companion.categories)):
                    return False
            if filters.max_rate is not None and companion.hourly_rate > filters.max_rate:
                return False
            if filters.interests:
                interest_set = {interest.lower() for interest in companion.interests}
                filter_set = {interest.lower() for interest in filters.interests}
                if not interest_set.intersection(filter_set):
                    return False
            return True

        return [companion for companion in companions if matches(companion)]

    def get_companion(self, companion_id: int) -> Companion:
        companion = storage.get_companion(companion_id)
        if not companion:
            raise KeyError("companion not found")
        return companion

    def create_booking(self, payload: BookingInput) -> Booking:
        companion = storage.get_companion(payload.companion_id)
        if not companion:
            raise KeyError("companion not found")
        booking = Booking(
            id=0,
            companion_id=companion.id,
            client_name=payload.client_name,
            activity_description=payload.activity_description,
            scheduled_at=payload.scheduled_at,
            duration_hours=payload.duration_hours,
        )
        return storage.add_booking(booking)

    def list_bookings_for_companion(self, companion_id: int) -> List[Booking]:
        if not storage.get_companion(companion_id):
            raise KeyError("companion not found")
        return storage.list_bookings_for_companion(companion_id)

    def update_booking_status(self, booking_id: int, status: str) -> Booking:
        parsed_status = self._parse_status(status)
        booking = storage.update_booking_status(booking_id, parsed_status)
        if not booking:
            raise KeyError("booking not found")
        return booking

    def upcoming_bookings(self, reference_time: datetime | None = None) -> List[Booking]:
        now = reference_time or datetime.utcnow()
        return storage.upcoming_bookings(now)

    def _parse_category(self, value: str) -> CompanionCategory:
        try:
            return CompanionCategory(value)
        except ValueError as exc:
            raise ValidationError(f"Unknown category '{value}'") from exc

    def _parse_status(self, value: str) -> BookingStatus:
        try:
            return BookingStatus(value)
        except ValueError as exc:
            raise ValidationError(f"Unknown booking status '{value}'") from exc

    def _build_slot(self, data: dict) -> AvailabilitySlot:
        required_fields = {"day_of_week", "start_time", "end_time"}
        if not required_fields.issubset(data):
            missing = required_fields - set(data)
            raise ValidationError(f"Availability slot missing fields: {', '.join(sorted(missing))}")
        return AvailabilitySlot(
            day_of_week=str(data["day_of_week"]),
            start_time=str(data["start_time"]),
            end_time=str(data["end_time"]),
        )


def get_service() -> CompanionConnectService:
    return CompanionConnectService()
