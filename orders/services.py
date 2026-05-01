from __future__ import annotations

from typing import TypedDict

from django.db import transaction
from django.db.models import Prefetch, QuerySet

from .exceptions import OrderNotFoundError, OrderValidationError
from .models import MenuItem, Order, OrderItem


class OrderItemData(TypedDict):
    menu_item_id: int
    quantity: int


_ITEMS_PREFETCH = Prefetch(
    "items",
    queryset=OrderItem.objects.select_related("menu_item"),
)


class OrderService:
    @staticmethod
    def get_order(order_id: int) -> Order:
        try:
            return Order.objects.prefetch_related(_ITEMS_PREFETCH).get(id=order_id)
        except Order.DoesNotExist:
            raise OrderNotFoundError(f"Order {order_id} not found")

    @staticmethod
    def get_orders_for_restaurant(
        restaurant_id: int,
        status: str | None = None,
    ) -> QuerySet[Order]:
        qs = Order.objects.filter(restaurant_id=restaurant_id).prefetch_related(
            _ITEMS_PREFETCH
        )
        if status is not None:
            qs = qs.filter(status=status)
        return qs

    @staticmethod
    def create_order(restaurant_id: int, items: list[OrderItemData]) -> Order:
        if not items:
            raise OrderValidationError("items must not be empty")

        for item in items:
            if item["quantity"] <= 0:
                raise OrderValidationError(
                    f"quantity must be greater than zero, got {item['quantity']}"
                )

        menu_item_ids = [item["menu_item_id"] for item in items]
        if len(menu_item_ids) != len(set(menu_item_ids)):
            raise OrderValidationError(
                "duplicate menuItemId values are not allowed in the same order"
            )

        fetched = MenuItem.objects.filter(
            id__in=menu_item_ids,
            restaurant_id=restaurant_id,
        )
        fetched_map: dict[int, MenuItem] = {mi.id: mi for mi in fetched}

        missing = [mid for mid in menu_item_ids if mid not in fetched_map]
        if missing:
            raise OrderValidationError(
                f"menu items not found or do not belong to this restaurant: {missing}"
            )

        unavailable = [
            fetched_map[mid].name
            for mid in menu_item_ids
            if not fetched_map[mid].is_available
        ]
        if unavailable:
            raise OrderValidationError(
                f"the following menu items are not available: {', '.join(unavailable)}"
            )

        with transaction.atomic():
            order = Order.objects.create(restaurant_id=restaurant_id)
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        menu_item_id=item["menu_item_id"],
                        quantity=item["quantity"],
                    )
                    for item in items
                ]
            )

        return Order.objects.prefetch_related(_ITEMS_PREFETCH).get(id=order.id)
