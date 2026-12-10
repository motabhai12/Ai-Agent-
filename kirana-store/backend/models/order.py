"""Domain models for Apna Kirana Store."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class KiranaPack:
    unit: str
    price: float
    mrp: float


@dataclass
class KiranaProduct:
    id: str
    name: str
    category: str
    packs: List[KiranaPack] = field(default_factory=list)


@dataclass
class CartItem:
    product_id: str
    name: str
    unit: str
    price_per_unit: float
    quantity: int

    @property
    def total_price(self) -> float:
        return self.price_per_unit * self.quantity


@dataclass
class KiranaOrder:
    order_id: str
    customer_name: str
    customer_phone: str
    address: str
    delivery_slot: str
    payment_method: str
    items: List[CartItem]
    subtotal: float
    discount: float
    delivery_fee: float
    total_amount: float
    status: str = "CONFIRMED"
    created_at: datetime = field(default_factory=datetime.now)
