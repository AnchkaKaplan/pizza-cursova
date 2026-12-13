from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from catalog.models import Ingredient
from core.api import error, json_object, permission_required
from .models import Supplier, Supply, SupplyItem, SupplyStatus


SUPPLIER_FIELDS = ("name", "contact_name", "phone", "email", "address", "note")


@require_http_methods(["GET", "POST"])
def suppliers(request):
    return create_supplier(request) if request.method == "POST" else list_suppliers(request)


@permission_required("supplies.view_supplier")
def list_suppliers(request):
    rows = Supplier.objects.order_by("name").values("id", *SUPPLIER_FIELDS)
    return JsonResponse({"items": list(rows)})


@permission_required("supplies.add_supplier")
def create_supplier(request):
    data = json_object(request) or {}
    supplier = Supplier(**{field: data[field] for field in SUPPLIER_FIELDS if field in data})
    try:
        supplier.full_clean()
        supplier.save()
    except ValidationError as exc:
        return JsonResponse({"errors": exc.message_dict}, status=400)
    except IntegrityError:
        return error("Поставщик с таким названием уже есть", 409)
    return JsonResponse({"id": supplier.pk}, status=201)


@require_http_methods(["GET", "POST"])
def supplies(request):
    return create_supply(request) if request.method == "POST" else list_supplies(request)


@permission_required("supplies.view_supply")
def list_supplies(request):
    rows = Supply.objects.order_by("-received_at", "-pk").values(
        "id", "supplier_id", "invoice_number", "received_at", status_name=F("status__name"),
    )
    return JsonResponse({"items": list(rows)})


@permission_required("supplies.add_supply")
def create_supply(request):
    data = json_object(request) or {}
    supplier_id = data.get("supplier_id")
    items = data.get("items")
    if type(supplier_id) is not int or not 0 < supplier_id <= 2**63 - 1:
        return error("Укажите supplier_id")
    if not isinstance(items, list) or not items:
        return error("Добавьте позиции поставки")
    positions = []
    try:
        for item in items:
            if not isinstance(item, dict):
                return error("Некорректная позиция поставки")
            ingredient_id = item.get("ingredient_id")
            if type(ingredient_id) is not int or not 0 < ingredient_id <= 2**63 - 1:
                return error("Укажите ingredient_id")
            position = SupplyItem(
                ingredient_id=ingredient_id, quantity=item.get("quantity"), price=item.get("price"),
            )
            position.full_clean(exclude=["supply"])
            positions.append(position)
        with transaction.atomic():
            status, _ = SupplyStatus.objects.get_or_create(name="Ожидается")
            supply = Supply(
                supplier_id=supplier_id, status=status, received_at=timezone.now(),
                invoice_number=data.get("invoice_number"),
            )
            supply.full_clean()
            supply.save()
            for position in positions:
                position.supply = supply
            SupplyItem.objects.bulk_create(positions)
    except ValidationError as exc:
        return JsonResponse({"errors": exc.message_dict}, status=400)
    except IntegrityError:
        return error("Конфликт при создании поставки", 409)
    return JsonResponse({"id": supply.pk}, status=201)


@require_GET
@permission_required("supplies.view_supply")
def supply_detail(request, supply_id):
    supply = Supply.objects.select_related("status").prefetch_related("items").filter(pk=supply_id).first()
    if supply is None:
        return error("Поставка не найдена", 404)
    return JsonResponse({
        "id": supply.pk, "supplier_id": supply.supplier_id,
        "status": supply.status.name, "invoice_number": supply.invoice_number,
        "received_at": supply.received_at, "total": supply.total,
        "items": [
            {"ingredient_id": item.ingredient_id, "quantity": item.quantity, "price": item.price}
            for item in supply.items.all()
        ],
    })


@require_POST
@permission_required("supplies.change_supply")
@transaction.atomic
def receive_supply(request, supply_id):
    supply = Supply.objects.select_for_update(of=("self",)).select_related("status").filter(pk=supply_id).first()
    if supply is None:
        return error("Поставка не найдена", 404)
    if supply.status.name == "Получена":
        return JsonResponse({"id": supply.pk, "status": supply.status.name})
    if supply.status.name != "Ожидается":
        return error("Можно принять только ожидаемую поставку", 409)
    for item in supply.items.order_by("ingredient_id", "pk"):
        Ingredient.objects.filter(pk=item.ingredient_id).update(
            balance=F("balance") + item.quantity, bought_price=item.price,
        )
    supply.status, _ = SupplyStatus.objects.get_or_create(name="Получена")
    supply.received_at = timezone.now()
    supply.save(update_fields=["status", "received_at"])
    return JsonResponse({"id": supply.pk, "status": supply.status.name})
