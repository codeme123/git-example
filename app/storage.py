from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from threading import Lock
from typing import Dict, Iterable, List, Sequence

from .entities import Booking, BookingStatus, Companion


class InMemoryStorage:
    """Thread-safe storage for early prototypes and unit tests."""

    def __init__(self) -> None:
        self._companions: Dict[int, Companion] = {}
        self._bookings: Dict[int, Booking] = {}
        self._lock = Lock()
        self._companion_seq = 0
        self._booking_seq = 0

    def reset(self) -> None:
        """Clear all stored data. Primarily used in tests."""
        with self._lock:
            self._companions.clear()
            self._bookings.clear()
            self._companion_seq = 0
            self._booking_seq = 0

    # Companion operations
    def add_companion(self, companion: Companion) -> Companion:
        with self._lock:
            self._companion_seq += 1
            persisted = replace(companion, id=self._companion_seq)
            self._companions[persisted.id] = persisted
            return persisted

    def get_companion(self, companion_id: int) -> Companion | None:
        return self._companions.get(companion_id)

    def list_companions(self) -> Sequence[Companion]:
        return tuple(self._companions.values())

    # Booking operations
    def add_booking(self, booking: Booking) -> Booking:
        with self._lock:
            self._booking_seq += 1
            persisted = replace(booking, id=self._booking_seq)
            self._bookings[persisted.id] = persisted
            return persisted

    def update_booking_status(self, booking_id: int, status: BookingStatus) -> Booking | None:
        with self._lock:
            existing = self._bookings.get(booking_id)
            if not existing:
                return None
            updated = existing.update_status(status)
            self._bookings[booking_id] = updated
            return updated

    def list_bookings_for_companion(self, companion_id: int) -> List[Booking]:
        return [booking for booking in self._bookings.values() if booking.companion_id == companion_id]

    def upcoming_bookings(self, reference_time: datetime) -> List[Booking]:
        return [booking for booking in self._bookings.values() if booking.scheduled_at >= reference_time]


storage = InMemoryStorage()
