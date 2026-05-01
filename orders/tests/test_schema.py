from __future__ import annotations

import pytest

from orders.factories import MenuItemFactory, OrderFactory, OrderItemFactory
from orders.models import Order

ORDER_QUERY = """
    query($id: ID!) {
        order(id: $id) {
            id
            status
            items {
                quantity
                menuItem { name price }
            }
        }
    }
"""

ORDERS_QUERY = """
    query($restaurantId: ID!, $status: String) {
        orders(restaurantId: $restaurantId, status: $status) {
            id
            status
        }
    }
"""

CREATE_ORDER_MUTATION = """
    mutation($input: CreateOrderInput!) {
        createOrder(input: $input) {
            order {
                id
                status
                items {
                    quantity
                    menuItem { name }
                }
            }
            errors
        }
    }
"""


# ---------------------------------------------------------------------------
# query { order }
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestOrderQuery:
    def test_returns_order_with_items(self, graphql_client, restaurant):
        item = MenuItemFactory(restaurant=restaurant)
        order = OrderFactory(restaurant=restaurant)
        OrderItemFactory(order=order, menu_item=item, quantity=2)

        response = graphql_client.execute(ORDER_QUERY, variables={"id": str(order.id)})

        assert "errors" not in response
        data = response["data"]["order"]
        assert int(data["id"]) == order.id
        assert data["status"] == Order.Status.PENDING.name
        assert len(data["items"]) == 1
        assert data["items"][0]["quantity"] == 2
        assert data["items"][0]["menuItem"]["name"] == item.name

    def test_returns_null_for_nonexistent_order(self, graphql_client, db):
        response = graphql_client.execute(ORDER_QUERY, variables={"id": "99999"})

        assert "errors" not in response
        assert response["data"]["order"] is None


# ---------------------------------------------------------------------------
# query { orders }
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestOrdersQuery:
    def test_returns_all_orders_for_restaurant(self, graphql_client, restaurant):
        pending = OrderFactory(restaurant=restaurant, status=Order.Status.PENDING)
        confirmed = OrderFactory(restaurant=restaurant, status=Order.Status.CONFIRMED)

        response = graphql_client.execute(
            ORDERS_QUERY, variables={"restaurantId": str(restaurant.id)}
        )

        assert "errors" not in response
        ids = {int(o["id"]) for o in response["data"]["orders"]}
        assert pending.id in ids
        assert confirmed.id in ids

    def test_filters_by_status(self, graphql_client, restaurant):
        OrderFactory(restaurant=restaurant, status=Order.Status.PENDING)
        confirmed = OrderFactory(restaurant=restaurant, status=Order.Status.CONFIRMED)

        response = graphql_client.execute(
            ORDERS_QUERY,
            variables={
                "restaurantId": str(restaurant.id),
                "status": Order.Status.CONFIRMED,
            },
        )

        assert "errors" not in response
        data = response["data"]["orders"]
        assert len(data) == 1
        assert int(data[0]["id"]) == confirmed.id

    def test_returns_empty_list_for_restaurant_with_no_orders(
        self, graphql_client, restaurant
    ):
        response = graphql_client.execute(
            ORDERS_QUERY, variables={"restaurantId": str(restaurant.id)}
        )

        assert "errors" not in response
        assert response["data"]["orders"] == []


# ---------------------------------------------------------------------------
# mutation { createOrder }
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCreateOrderMutation:
    def test_creates_order_and_returns_it(self, graphql_client, restaurant, menu_item):
        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={
                "input": {
                    "restaurantId": str(restaurant.id),
                    "items": [{"menuItemId": str(menu_item.id), "quantity": 3}],
                }
            },
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["errors"] == []
        assert payload["order"]["id"] is not None
        assert payload["order"]["status"] == Order.Status.PENDING.name
        assert len(payload["order"]["items"]) == 1
        assert payload["order"]["items"][0]["quantity"] == 3

    def test_returns_error_for_empty_items(self, graphql_client, restaurant):
        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={"input": {"restaurantId": str(restaurant.id), "items": []}},
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["order"] is None
        assert len(payload["errors"]) > 0

    def test_returns_error_for_zero_quantity(
        self, graphql_client, restaurant, menu_item
    ):
        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={
                "input": {
                    "restaurantId": str(restaurant.id),
                    "items": [{"menuItemId": str(menu_item.id), "quantity": 0}],
                }
            },
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["order"] is None
        assert len(payload["errors"]) > 0

    def test_returns_error_for_negative_quantity(
        self, graphql_client, restaurant, menu_item
    ):
        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={
                "input": {
                    "restaurantId": str(restaurant.id),
                    "items": [{"menuItemId": str(menu_item.id), "quantity": -1}],
                }
            },
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["order"] is None
        assert len(payload["errors"]) > 0

    def test_returns_error_for_unavailable_item(self, graphql_client, restaurant):
        unavailable = MenuItemFactory(restaurant=restaurant, is_available=False)

        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={
                "input": {
                    "restaurantId": str(restaurant.id),
                    "items": [{"menuItemId": str(unavailable.id), "quantity": 1}],
                }
            },
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["order"] is None
        assert "not available" in payload["errors"][0]

    def test_returns_error_for_duplicate_menu_item_id(
        self, graphql_client, restaurant, menu_item
    ):
        response = graphql_client.execute(
            CREATE_ORDER_MUTATION,
            variables={
                "input": {
                    "restaurantId": str(restaurant.id),
                    "items": [
                        {"menuItemId": str(menu_item.id), "quantity": 1},
                        {"menuItemId": str(menu_item.id), "quantity": 2},
                    ],
                }
            },
        )

        assert "errors" not in response
        payload = response["data"]["createOrder"]
        assert payload["order"] is None
        assert len(payload["errors"]) > 0
