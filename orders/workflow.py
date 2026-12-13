from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from core.api import error, json_object, permission_required
from catalog.models import Ingredient
from .models import Order, OrderStatus


NEXT_STATUS = {"Принят": "В приготовлении", "В приготовлении": "Готов", "Готов": "Выдан"}


@require_GET
def order_statuses(request):
    return JsonResponse({"items": list(OrderStatus.objects.order_by("pk").values("id", "name"))})


@require_GET
def my_orders(request):
    if not request.user.is_authenticated:
        return error("Войдите в аккаунт", 401)
    orders = Order.objects.filter(customer__user=request.user).order_by("-ordered_at", "-pk")
    return JsonResponse({"orders": [
        {"number": order.number, "status": order.status.name, "ordered_at": order.ordered_at,
         "fulfillment_method": order.fulfillment_method}
        for order in orders.select_related("status")
    ]})


@require_http_methods(["PATCH"])
@permission_required("orders.change_order")
@transaction.atomic
def change_status(request, number):
    order = Order.objects.select_for_update(of=("self",)).select_related("status").filter(number=number).first()
    if order is None:
        return error("Заказ не найден", 404)
    data = json_object(request) or {}
    status_id = data.get("status_id")
    if type(status_id) is not int or not 0 < status_id <= 2**63 - 1:
        return error("Укажите status_id")
    status = OrderStatus.objects.filter(pk=status_id).first()
    if status is None:
        return error("Статус не найден", 404)
    if status.pk != order.status_id:
        if NEXT_STATUS.get(order.status.name) != status.name:
            return error("Этот переход статуса недопустим", 409)
        order.status = status
        if status.name == "Выдан":
            order.served_at = timezone.now()
        order.save(update_fields=["status", "served_at"])
    return JsonResponse({"number": order.number, "status": status.name, "served_at": order.served_at})


@require_POST
@permission_required("orders.change_order")
@transaction.atomic
def cancel_order(request, number):
    order = Order.objects.select_for_update(of=("self",)).select_related("status").filter(number=number).first()
    if order is None:
        return error("Заказ не найден", 404)
    if order.status.name == "Выдан":
        return error("Выданный заказ нельзя отменить", 409)
    status, _ = OrderStatus.objects.get_or_create(name="Отменён")
    if order.status_id != status.pk:
        for ingredient_id in sorted(order.stock_used, key=int):
            Ingredient.objects.filter(pk=int(ingredient_id)).update(
                balance=F("balance") + Decimal(order.stock_used[ingredient_id]),
            )
        order.status = status
        order.save(update_fields=["status"])
    return JsonResponse({"number": order.number, "status": status.name})
