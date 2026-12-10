"""Automated QA Test Suite for Apna Kirana Store Service."""

import pytest

from models.order import CartItem
from services.kirana_service import KiranaEngine


@pytest.fixture
def engine():
    return KiranaEngine()


def test_cart_calculation_below_free_delivery_threshold(engine):
    items = [
        CartItem(product_id="krn-1", name="Aashirvaad Atta", unit="1 kg", price_per_unit=58.0, quantity=2),
        CartItem(product_id="krn-6", name="Everest Masala", unit="100 g", price_per_unit=82.0, quantity=1),
    ]
    bill = engine.calculate_cart_bill(items)
    assert bill["subtotal"] == 198.0
    assert bill["delivery_fee"] == 30.0
    assert bill["total"] == 228.0


def test_free_delivery_threshold_waiver(engine):
    items = [
        CartItem(product_id="krn-4", name="Amul Cow Ghee", unit="1 Litre", price_per_unit=595.0, quantity=1)
    ]
    bill = engine.calculate_cart_bill(items)
    assert bill["subtotal"] == 595.0
    assert bill["delivery_fee"] == 0.0
    assert bill["total"] == 595.0


def test_coupon_discount_applied_when_eligible(engine):
    items = [
        CartItem(product_id="krn-2", name="Daawat Basmati", unit="5 kg", price_per_unit=440.0, quantity=1)
    ]
    bill = engine.calculate_cart_bill(items, coupon_code="KIRANA50")
    assert bill["subtotal"] == 440.0
    assert bill["discount"] == 50.0
    assert bill["delivery_fee"] == 30.0
    assert bill["total"] == 420.0


def test_coupon_discount_not_applied_below_min_order(engine):
    items = [
        CartItem(product_id="krn-1", name="Aashirvaad Atta", unit="1 kg", price_per_unit=58.0, quantity=2)
    ]
    bill = engine.calculate_cart_bill(items, coupon_code="KIRANA50")
    assert bill["discount"] == 0.0


def test_create_order_success(engine):
    items = [
        CartItem(product_id="krn-3", name="Tata Toor Dal", unit="1 kg", price_per_unit=178.0, quantity=3)
    ]
    order = engine.create_order(
        customer_name="Aarav Mehta",
        customer_phone="9876543210",
        address="B-204, Royal Palms, MG Road",
        delivery_slot="Instant 30-Min",
        payment_method="UPI / QR Code",
        items=items,
    )
    assert order.order_id.startswith("KRN-")
    assert order.status == "CONFIRMED"
    assert order.total_amount == 534.0


def test_create_order_invalid_phone_rejected(engine):
    items = [
        CartItem(product_id="krn-1", name="Atta", unit="1 kg", price_per_unit=58.0, quantity=1)
    ]
    with pytest.raises(ValueError, match="Invalid phone number"):
        engine.create_order(
            customer_name="Test User",
            customer_phone="12345",
            address="Valid address string",
            delivery_slot="Morning",
            payment_method="COD",
            items=items,
        )
