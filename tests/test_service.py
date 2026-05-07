from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.entities import BookingStatus, CompanionCategory, ValidationError
from app.service import (
    BookingInput,
    CompanionConnectService,
    CompanionInput,
    SearchFilters,
)
from app.storage import storage


@pytest.fixture(autouse=True)
def reset_storage() -> None:
    storage.reset()


def build_companion_input(**overrides):
    payload = CompanionInput(
        name="Maya Patel",
        headline="City explorer and conversationalist",
        categories=[CompanionCategory.GUIDE.value, CompanionCategory.SOCIALIZER.value],
        interests=["museums", "coffee"],
        hourly_rate=45.0,
        languages=["English", "Hindi"],
        availability=[
            {"day_of_week": "saturday", "start_time": "10:00", "end_time": "14:00"}
        ],
        bio="Long-time local who loves showing visitors hidden gems while offering thoughtful conversation.",
    )
    for key, value in overrides.items():
        setattr(payload, key, value)
    return payload


def test_register_and_fetch_companion() -> None:
    service = CompanionConnectService()
    registered = service.register_companion(build_companion_input())

    assert registered.id == 1
    fetched = service.get_companion(registered.id)
    assert fetched.name == "Maya Patel"
    assert CompanionCategory.GUIDE in fetched.categories


def test_search_companions_by_interest_and_rate() -> None:
    service = CompanionConnectService()
    service.register_companion(build_companion_input())
    results = service.list_companions(SearchFilters(interests=["coffee"], max_rate=50))
    assert len(list(results)) == 1


def test_search_companions_no_match() -> None:
    service = CompanionConnectService()
    service.register_companion(build_companion_input(hourly_rate=80))
    results = list(service.list_companions(SearchFilters(max_rate=50)))
    assert results == []


def test_booking_workflow_and_status_update() -> None:
    service = CompanionConnectService()
    companion = service.register_companion(build_companion_input())
    scheduled_time = datetime.utcnow() + timedelta(days=1)

    booking = service.create_booking(
        BookingInput(
            companion_id=companion.id,
            client_name="Alex Kim",
            activity_description="Coffee tour",
            scheduled_at=scheduled_time,
            duration_hours=2,
        )
    )

    assert booking.status == BookingStatus.REQUESTED

    updated = service.update_booking_status(booking.id, BookingStatus.CONFIRMED.value)
    assert updated.status == BookingStatus.CONFIRMED

    bookings = service.list_bookings_for_companion(companion.id)
    assert len(bookings) == 1
    assert bookings[0].id == booking.id


def test_upcoming_bookings_filters_by_time() -> None:
    service = CompanionConnectService()
    companion = service.register_companion(build_companion_input())
    reference_time = datetime.utcnow() + timedelta(days=2)

    service.create_booking(
        BookingInput(
            companion_id=companion.id,
            client_name="Jordan",
            activity_description="Museum day",
            scheduled_at=reference_time + timedelta(hours=1),
            duration_hours=3,
        )
    )

    future = service.upcoming_bookings(reference_time)
    assert len(future) == 1
    assert future[0].activity_description == "Museum day"


def test_rejects_unknown_category() -> None:
    service = CompanionConnectService()
    with pytest.raises(ValidationError):
        service.register_companion(
            build_companion_input(categories=["unknown"])
        )


def test_rejects_unknown_booking_status() -> None:
    service = CompanionConnectService()
    companion = service.register_companion(build_companion_input())
    booking = service.create_booking(
        BookingInput(
            companion_id=companion.id,
            client_name="Alex",
            activity_description="City walk",
            scheduled_at=datetime.utcnow() + timedelta(days=1),
            duration_hours=2,
        )
    )

    with pytest.raises(ValidationError):
        service.update_booking_status(booking.id, "invalid")
