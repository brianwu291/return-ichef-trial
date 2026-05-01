from __future__ import annotations

import graphene
from graphene_django import DjangoObjectType

from .exceptions import OrderNotFoundError, OrderValidationError
from .models import MenuItem, Order, OrderItem
from .services import OrderService


class MenuItemType(DjangoObjectType):
    class Meta:
        model = MenuItem
        fields = ("id", "name", "price")


class OrderItemType(DjangoObjectType):
    menu_item = graphene.Field(MenuItemType)

    class Meta:
        model = OrderItem
        fields = ("quantity",)

    def resolve_menu_item(root: OrderItem, info: graphene.ResolveInfo) -> MenuItem:
        # select_related("menu_item") is applied in _ITEMS_PREFETCH — no DB hit
        return root.menu_item


class OrderType(DjangoObjectType):
    items = graphene.List(graphene.NonNull(OrderItemType))

    class Meta:
        model = Order
        fields = ("id", "status", "created_at")

    def resolve_items(root: Order, info: graphene.ResolveInfo) -> object:
        # prefetch_related(_ITEMS_PREFETCH) is applied in the service — no DB hit
        return root.items.all()


class OrderItemInput(graphene.InputObjectType):
    menu_item_id = graphene.ID(required=True)
    quantity = graphene.Int(required=True)


class CreateOrderInput(graphene.InputObjectType):
    restaurant_id = graphene.ID(required=True)
    items = graphene.List(graphene.NonNull(OrderItemInput), required=True)


class CreateOrderPayload(graphene.ObjectType):
    order = graphene.Field(OrderType)
    errors = graphene.List(graphene.NonNull(graphene.String))


class CreateOrder(graphene.Mutation):
    class Arguments:
        input = CreateOrderInput(required=True)

    Output = CreateOrderPayload

    def mutate(
        root: None, info: graphene.ResolveInfo, input: CreateOrderInput
    ) -> CreateOrderPayload:
        try:
            items = [
                {"menu_item_id": int(item.menu_item_id), "quantity": item.quantity}
                for item in input.items
            ]
            order = OrderService.create_order(
                restaurant_id=int(input.restaurant_id),
                items=items,
            )
            return CreateOrderPayload(order=order, errors=[])
        except OrderValidationError as exc:
            return CreateOrderPayload(order=None, errors=[str(exc)])


class Query(graphene.ObjectType):
    order = graphene.Field(OrderType, id=graphene.ID(required=True))
    orders = graphene.List(
        graphene.NonNull(OrderType),
        restaurant_id=graphene.ID(required=True),
        status=graphene.String(),
    )

    def resolve_order(root: None, info: graphene.ResolveInfo, id: str) -> Order | None:
        try:
            return OrderService.get_order(order_id=int(id))
        except OrderNotFoundError:
            return None

    def resolve_orders(
        root: None,
        info: graphene.ResolveInfo,
        restaurant_id: str,
        status: str | None = None,
    ) -> object:
        return OrderService.get_orders_for_restaurant(
            restaurant_id=int(restaurant_id),
            status=status,
        )


class Mutation(graphene.ObjectType):
    create_order = CreateOrder.Field()


schema = graphene.Schema(query=Query, mutation=Mutation)
