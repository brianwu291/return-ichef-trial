from __future__ import annotations

from decimal import Decimal

import factory
from factory.django import DjangoModelFactory

from .models import MenuItem, Order, OrderItem, Restaurant


class RestaurantFactory(DjangoModelFactory):
    class Meta:
        model = Restaurant

    name = factory.Sequence(lambda n: f"Restaurant {n}")


class MenuItemFactory(DjangoModelFactory):
    class Meta:
        model = MenuItem

    restaurant = factory.SubFactory(RestaurantFactory)
    name = factory.Sequence(lambda n: f"Item {n}")
    price = factory.LazyFunction(lambda: Decimal("10.00"))
    is_available = True


class OrderFactory(DjangoModelFactory):
    class Meta:
        model = Order

    restaurant = factory.SubFactory(RestaurantFactory)
    status = Order.Status.PENDING


class OrderItemFactory(DjangoModelFactory):
    class Meta:
        model = OrderItem

    order = factory.SubFactory(OrderFactory)
    menu_item = factory.SubFactory(MenuItemFactory)
    quantity = 1
