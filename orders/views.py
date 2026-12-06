import json
from decimal import Decimal

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from core.db import get_connection
from pizzerias.models import PickupLocation

from .models.order import Order, generate_order_number

@require_GET
def order_detail(request, number):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.number, o.fulfillment_method, o.pickup_location_id,
                       p.number AS location_number, p.location_type
                FROM orders AS o
                LEFT JOIN pickup_locations AS p ON p.id = o.pickup_location_id
                WHERE o.number = %s
                """,
                (number,),
            )
            order = cur.fetchone()
            if order is None:
                return JsonResponse({"error":"Заказ не найден"}, status=404)
            location_number = order.pop("location_number")
            location_type = order.pop("location_type")
            order["pickup_location"] = (
                str(PickupLocation(number=location_number, location_type=location_type))
                if order["pickup_location_id"] is not None else None
            )
            
            cur.execute(
                """
                SELECT menu_items.name, order_items.price AS unit_price, order_items.quantity
             
                FROM menu_items

                JOIN order_items ON menu_items.id = order_items.menu_item_id

                JOIN orders ON orders.id = order_items.order_id
                WHERE orders.number = %s
                """,
                (number,)
            )
            order_items = cur.fetchall()
            order["items"] = order_items

            order["total"] = sum(
                (item["unit_price"] * item["quantity"] for item in order_items),
                Decimal("0.00"),
            )
        return JsonResponse({"order": order})

def positive_integer(value, maximum=2**63 - 1):
    return type(value) is int and 0 < value <= maximum


@require_POST
def order_create(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный JSON"}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Ожидается объект JSON"}, status=400)

    pizzeria_id = data.get("pizzeria_id")
    method = data.get("fulfillment_method")
    location_id = data.get("pickup_location_id")
    items = data.get("items")
    if not positive_integer(pizzeria_id):
        return JsonResponse({"error": "Неверное значение pizzeria_id"}, status=400)
    if method not in Order.FulfillmentMethod.values:
        return JsonResponse({"error": "Выберите dine_in или takeaway"}, status=400)
    if location_id is not None:
        if method != Order.FulfillmentMethod.DINE_IN:
            return JsonResponse({"error": "Место выдачи доступно только для заказа в зале"}, status=400)
        if not positive_integer(location_id):
            return JsonResponse({"error": "Неверное значение pickup_location_id"}, status=400)
    if not isinstance(items, list) or not items:
        return JsonResponse({"error": "Добавьте хотя бы одно блюдо"}, status=400)
    for item in items:
        if not isinstance(item, dict) or not positive_integer(item.get("menu_item_id")):
            return JsonResponse({"error": "Неверное значение menu_item_id"}, status=400)
        if not positive_integer(item.get("quantity"), maximum=2**31 - 1):
            return JsonResponse({"error": "Неверное значение quantity"}, status=400)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM pizzerias WHERE id = %s AND status = 'open'", (pizzeria_id,))
            if cur.fetchone() is None:
                return JsonResponse({"error": "Пиццерия не принимает заказы"}, status=400)

            if location_id is not None:
                cur.execute(
                    """
                    SELECT id FROM pickup_locations
                    WHERE id = %s AND pizzeria_id = %s AND number <> 'legacy_dine_in'
                    """,
                    (location_id, pizzeria_id),
                )
                if cur.fetchone() is None:
                    return JsonResponse({"error": "Выберите место выдачи в этой пиццерии"}, status=400)

            positions = []
            for item in items:
                cur.execute(
                    """
                    SELECT id, price FROM menu_items
                    WHERE id = %s AND pizzeria_id = %s AND availability = TRUE
                    """,
                    (item["menu_item_id"], pizzeria_id),
                )
                dish = cur.fetchone()
                if dish is None:
                    return JsonResponse({"error": f"Блюдо {item['menu_item_id']} недоступно"}, status=400)
                positions.append((dish["id"], item["quantity"], dish["price"]))

            # Тестовый сценарий до подключения входа.
            cur.execute(
                """
                SELECT e.id AS employee_id, s.id AS status_id
                FROM employees AS e
                CROSS JOIN order_statuses AS s
                WHERE e.login = 'test_order_cashier' AND e.pizzeria_id = %s
                  AND e.status = 'working' AND s.name = 'Принят'
                """,
                (pizzeria_id,),
            )
            test_setup = cur.fetchone()
            if test_setup is None:
                return JsonResponse({"error": "Для пиццерии не настроен тестовый кассир или статус"}, status=400)

            cur.execute(
                """
                INSERT INTO orders (
                    number, pizzeria_id, employee_id, status_id,
                    ordered_at, fulfillment_method, pickup_location_id
                )
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, %s, %s)
                RETURNING id, number
                """,
                (generate_order_number(), pizzeria_id, test_setup["employee_id"],
                 test_setup["status_id"], method, location_id),
            )
            order = cur.fetchone()
            cur.executemany(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, price, comment)
                VALUES (%s, %s, %s, %s, '')
                """,
                [(order["id"], dish_id, quantity, price) for dish_id, quantity, price in positions],
            )

    return JsonResponse({"number": order["number"]}, status=201)
