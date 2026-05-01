from __future__ import annotations

import pytest

from orders.factories import MenuItemFactory, OrderFactory, RestaurantFactory


@pytest.fixture
def restaurant(db):
    return RestaurantFactory()


@pytest.fixture
def menu_item(restaurant):
    return MenuItemFactory(restaurant=restaurant)


@pytest.fixture
def order(restaurant):
    return OrderFactory(restaurant=restaurant)
