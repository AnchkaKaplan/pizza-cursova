from django.db.models import F, Sum
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET

from core.api import error, permission_required
from orders.models import Order
from pizzerias.models import Pizzeria
from promotions.models import Promotion
from .models import Ingredient


@require_GET
def pizzeria_detail(request, pizzeria_id):
    pizzeria = Pizzeria.objects.filter(pk=pizzeria_id).values(
        "id", "name", "address", "phone", "email", "opening_hours", "status",
    ).first()
    return JsonResponse(pizzeria) if pizzeria else error("Пиццерия не найдена", 404)


@require_GET
@permission_required("catalog.view_ingredient")
def ingredients(request):
    rows = Ingredient.objects.order_by("name")
    if request.GET.get("low_stock") == "true":
        rows = rows.filter(balance__lte=F("min_balance"))
    return JsonResponse({"items": list(rows.values(
        "id", "name", "balance", "min_balance", "availability",
        unit=F("ingredient_count__short_name"),
    ))})


@require_GET
def promotions(request):
    now = timezone.now()
    rows = Promotion.objects.filter(active=True, starts_at__lte=now, ends_at__gte=now).order_by("name")
    return JsonResponse({"items": list(rows.values(
        "id", "name", "discount_value", "starts_at", "ends_at", "conditions",
        discount_type_name=F("discount_type__name"),
    ))})


def report_orders(request):
    try:
        start = parse_date(request.GET.get("from", ""))
        end = parse_date(request.GET.get("to", ""))
    except ValueError:
        return None
    if start is None or end is None or start > end:
        return None
    return Order.objects.filter(
        status__name="Выдан", ordered_at__date__range=(start, end),
    )


@require_GET
@permission_required("orders.view_order")
def sales_report(request):
    orders = report_orders(request)
    if orders is None:
        return error("Укажите даты from и to в формате YYYY-MM-DD")
    totals = orders.aggregate(
        gross_revenue=Sum(F("items__price") * F("items__quantity"), default=0),
        quantity=Sum("items__quantity", default=0),
    )
    totals["discounts"] = orders.aggregate(total=Sum("discount_amount", default=0))["total"]
    totals["revenue"] = totals["gross_revenue"] - totals["discounts"]
    return JsonResponse(totals)


@require_GET
@permission_required("orders.view_order")
@permission_required("catalog.view_menuitem")
def food_cost_report(request):
    orders = report_orders(request)
    if orders is None:
        return error("Укажите даты from и to в формате YYYY-MM-DD")
    totals = orders.aggregate(
        gross_revenue=Sum(F("items__price") * F("items__quantity"), default=0),
        estimated_cost=Sum(F("items__menu_item__cost_price") * F("items__quantity"), default=0),
    )
    discounts = orders.aggregate(total=Sum("discount_amount", default=0))["total"]
    totals["revenue"] = totals["gross_revenue"] - discounts
    totals["estimated_margin"] = totals["revenue"] - totals["estimated_cost"]
    return JsonResponse(totals)
