"""Domain models for Hotel & Restaurant reservations."""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List


@dataclass
class Room:
    id: str
    name: str
    rate_per_night: float
    max_guests: int
    is_available: bool = True


@dataclass
class Hotel:
    id: str
    name: str
    location: str
    rooms: List[Room] = field(default_factory=list)


@dataclass
class RestaurantTable:
    table_number: int
    capacity: int
    is_reserved: bool = False


@dataclass
class Reservation:
    reference_id: str
    service_type: str  # 'hotel' or 'restaurant'
    property_name: str
    guest_name: str
    guest_email: str
    booking_date: date
    details: Dict
    total_amount: float
    status: str = "CONFIRMED"
