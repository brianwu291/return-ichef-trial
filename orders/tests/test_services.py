from __future__ import annotations

import pytest

from orders.exceptions import OrderNotFoundError, OrderValidationError
from orders.factories import (
    MenuItemFactory,
    OrderFactory,
    OrderItemFactory,
    RestaurantFactory,
)
from orders.models import Order, OrderItem
from orders.services import OrderService

# ---------------------------------------------------------------------------
# OrderService.get_order
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestGetOrder:
    def test_returns_order_when_found(self, order):
        result = OrderService.get_order(order_id=order.id)
        assert result.id == order.id

    def test_raises_when_not_found(self, db):
        with pytest.raises(OrderNotFoundError):
            OrderService.get_order(order_id=99999)

    def test_items_are_prefetched(self, django_assert_num_queries, restaurant):
        item = MenuItemFactory(restaurant=restaurant)
        order = OrderFactory(restaurant=restaurant)
        OrderItemFactory(order=order, menu_item=item)

        with django_assert_num_queries(2):
            result = OrderService.get_order(order_id=order.id)
            _ = list(result.items.all())
            _ = result.items.all()[0].menu_item


# ---------------------------------------------------------------------------
# OrderService.get_orders_for_restaurant
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestGetOrdersForRestaurant:
    def test_returns_all_orders_for_restaurant(self, restaurant):
        pending = OrderFactory(restaurant=restaurant, status=Order.Status.PENDING)
        confirmed = OrderFactory(restaurant=restaurant, status=Order.Status.CONFIRMED)

        result = list(
            OrderService.get_orders_for_restaurant(restaurant_id=restaurant.id)
        )
        ids = {o.id for o in result}

        assert pending.id in ids
        assert confirmed.id in ids

    def test_does_not_return_other_restaurants_orders(self, restaurant):
        own = OrderFactory(restaurant=restaurant)
        other = OrderFactory()  # different restaurant via SubFactory

        result = list(
            OrderService.get_orders_for_restaurant(restaurant_id=restaurant.id)
        )
        ids = {o.id for o in result}

        assert own.id in ids
        assert other.id not in ids

    def test_filters_by_status(self, restaurant):
        OrderFactory(restaurant=restaurant, status=Order.Status.PENDING)
        confirmed = OrderFactory(restaurant=restaurant, status=Order.Status.CONFIRMED)

        result = list(
            OrderService.get_orders_for_restaurant(
                restaurant_id=restaurant.id, status=Order.Status.CONFIRMED
            )
        )

        assert len(result) == 1
        assert result[0].id == confirmed.id

    def test_returns_empty_when_status_has_no_matches(self, restaurant):
        OrderFactory(restaurant=restaurant, status=Order.Status.PENDING)

        result = list(
            OrderService.get_orders_for_restaurant(
                restaurant_id=restaurant.id, status=Order.Status.CANCELLED
            )
        )

        assert result == []

    def test_items_are_prefetched_across_multiple_orders(
        self, django_assert_num_queries, restaurant
    ):
        item = MenuItemFactory(restaurant=restaurant)
        orders = OrderFactory.create_batch(3, restaurant=restaurant)
        for o in orders:
            OrderItemFactory(order=o, menu_item=item)

        with django_assert_num_queries(2):
            results = list(
                OrderService.get_orders_for_restaurant(restaurant_id=restaurant.id)
            )
            for o in results:
                _ = list(o.items.all())


# ---------------------------------------------------------------------------
# OrderService.create_order
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCreateOrder:
    def test_creates_order_with_items(self, restaurant, menu_item):
        item_b = MenuItemFactory(restaurant=restaurant)

        order = OrderService.create_order(
            restaurant_id=restaurant.id,
            items=[
                {"menu_item_id": menu_item.id, "quantity": 2},
                {"menu_item_id": item_b.id, "quantity": 1},
            ],
        )

        assert order.restaurant_id == restaurant.id
        assert order.status == Order.Status.PENDING
        assert OrderItem.objects.filter(order=order).count() == 2

    def test_raises_when_items_is_empty(self, restaurant):
        with pytest.raises(OrderValidationError, match="empty"):
            OrderService.create_order(restaurant_id=restaurant.id, items=[])

    def test_raises_when_quantity_is_zero(self, restaurant, menu_item):
        with pytest.raises(OrderValidationError, match="greater than zero"):
            OrderService.create_order(
                restaurant_id=restaurant.id,
                items=[{"menu_item_id": menu_item.id, "quantity": 0}],
            )

    def test_raises_when_quantity_is_negative(self, restaurant, menu_item):
        with pytest.raises(OrderValidationError, match="greater than zero"):
            OrderService.create_order(
                restaurant_id=restaurant.id,
                items=[{"menu_item_id": menu_item.id, "quantity": -1}],
            )

    def test_raises_when_duplicate_menu_item_id(self, restaurant, menu_item):
        with pytest.raises(OrderValidationError, match="duplicate"):
            OrderService.create_order(
                restaurant_id=restaurant.id,
                items=[
                    {"menu_item_id": menu_item.id, "quantity": 1},
                    {"menu_item_id": menu_item.id, "quantity": 2},
                ],
            )

    def test_raises_when_menu_item_belongs_to_different_restaurant(self, restaurant):
        foreign_item = MenuItemFactory()  # SubFactory creates a different restaurant

        with pytest.raises(OrderValidationError, match="not found or do not belong"):
            OrderService.create_order(
                restaurant_id=restaurant.id,
                items=[{"menu_item_id": foreign_item.id, "quantity": 1}],
            )

    def test_raises_when_menu_item_is_unavailable(self, restaurant):
        unavailable = MenuItemFactory(restaurant=restaurant, is_available=False)

        with pytest.raises(OrderValidationError, match="not available"):
            OrderService.create_order(
                restaurant_id=restaurant.id,
                items=[{"menu_item_id": unavailable.id, "quantity": 1}],
            )

    def test_no_order_created_when_validation_fails(self, restaurant):
        count_before = Order.objects.count()

        with pytest.raises(OrderValidationError):
            OrderService.create_order(restaurant_id=restaurant.id, items=[])

        assert Order.objects.count() == count_before
