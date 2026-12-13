import json
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from psycopg.types.json import Jsonb

from core.api import error
from core.db import get_connection
from customers.models import Customer
from pizzerias.models import PickupLocation

from .models.order import Order, generate_order_number


def local_guest(request):
    return (
        settings.DEBUG and not request.user.is_authenticated
        and request.META.get("REMOTE_ADDR") in {"127.0.0.1", "::1"}
    )


@require_GET
def order_detail(request, number):
    can_view_all = request.user.has_perm("orders.view_order") or local_guest(request)
    if not can_view_all and not request.user.is_authenticated:
        return error("Войдите в аккаунт", 401)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.number, o.fulfillment_method, o.pickup_location_id, o.discount_amount,
                       p.number AS location_number, p.location_type
                FROM orders AS o
                LEFT JOIN pickup_locations AS p ON p.id = o.pickup_location_id
                LEFT JOIN customers AS c ON c.id = o.customer_id
                WHERE o.number = %s
                  AND (%s OR c.user_id = %s)
                """,
                (number, can_view_all, request.user.pk),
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
            ) - order["discount_amount"]
        return JsonResponse({"order": order})

def positive_integer(value, maximum=2**63 - 1):
    return type(value) is int and 0 < value <= maximum


@require_POST
def order_create(request):
    if not request.user.is_authenticated and not local_guest(request):
        return error("Войдите в аккаунт", 401)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный JSON"}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Ожидается объект JSON"}, status=400)

    pizzeria_id = data.get("pizzeria_id")
    method = data.get("fulfillment_method")
    location_id = data.get("pickup_location_id")
    promotion_id = data.get("promotion_id")
    items = data.get("items")
    customer_id = None
    if request.user.is_authenticated:
        customer_id = Customer.objects.filter(user=request.user).values_list("pk", flat=True).first()
        if customer_id is None and not request.user.has_perm("orders.add_order"):
            return error("К аккаунту не привязан покупатель", 403)
        if request.user.has_perm("orders.add_order") and "customer_id" in data:
            customer_id = data["customer_id"]
            if not positive_integer(customer_id) or not Customer.objects.filter(pk=customer_id).exists():
                return error("Покупатель не найден")
    if not positive_integer(pizzeria_id):
        return JsonResponse({"error": "Неверное значение pizzeria_id"}, status=400)
    if promotion_id is not None and not positive_integer(promotion_id):
        return error("Некорректный promotion_id")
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

            cur.execute(
                """
                SELECT e.id AS employee_id, s.id AS status_id
                FROM employees AS e
                CROSS JOIN order_statuses AS s
                WHERE e.pizzeria_id = %s
                  AND (e.login = %s OR (%s AND e.login = 'test_order_cashier')
                       OR (%s AND e.position_id IN (SELECT id FROM positions WHERE name = 'Кассир')))
                  AND e.status = 'working' AND s.name = 'Принят'
                ORDER BY CASE WHEN e.login = %s THEN 0 ELSE 1 END, e.id
                LIMIT 1
                """,
                (pizzeria_id, request.user.get_username(), settings.DEBUG,
                 customer_id is not None, request.user.get_username()),
            )
            test_setup = cur.fetchone()
            if test_setup is None:
                return error("Для пиццерии не настроен кассир или статус «Принят»")

            subtotal = sum(quantity * price for _, quantity, price in positions)
            discount = Decimal("0.00")
            if promotion_id is not None:
                cur.execute(
                    """
                    SELECT p.discount_value, p.conditions, d.name AS discount_type
                    FROM promotions p JOIN discount_types d ON d.id = p.discount_type_id
                    WHERE p.id = %s AND p.active
                      AND CURRENT_TIMESTAMP BETWEEN p.starts_at AND p.ends_at
                    """,
                    (promotion_id,),
                )
                promotion = cur.fetchone()
                if promotion is None:
                    return error("Акция не действует")
                if promotion["conditions"].strip() or promotion["discount_type"] == "Подарок":
                    return error("Эта акция требует ручной проверки условий")
                discount = promotion["discount_value"]
                if promotion["discount_type"] == "Процент":
                    discount = (subtotal * discount / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                discount = min(discount, subtotal)

            quantities = Counter()
            for dish_id, quantity, _ in positions:
                quantities[dish_id] += quantity
            cur.execute(
                """
                SELECT menu_item_id, ingredient_id, count
                FROM menu_item_ingredients WHERE menu_item_id = ANY(%s)
                """,
                (list(quantities),),
            )
            stock_used = Counter()
            for recipe in cur.fetchall():
                stock_used[recipe["ingredient_id"]] += recipe["count"] * quantities[recipe["menu_item_id"]]
            if stock_used:
                cur.execute(
                    """
                    SELECT id, balance, availability FROM ingredients
                    WHERE id = ANY(%s) ORDER BY id FOR UPDATE
                    """,
                    (list(stock_used),),
                )
                for ingredient in cur.fetchall():
                    if not ingredient["availability"] or ingredient["balance"] < stock_used[ingredient["id"]]:
                        return error("Для заказа не хватает ингредиентов", 409)

            cur.execute(
                """
                INSERT INTO orders (
                    number, pizzeria_id, customer_id, employee_id, status_id,
                    ordered_at, fulfillment_method, pickup_location_id, promotion_id, discount_amount, stock_used
                )
                VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP, %s, %s, %s, %s, %s)
                RETURNING id, number
                """,
                (generate_order_number(), pizzeria_id, customer_id, test_setup["employee_id"],
                 test_setup["status_id"], method, location_id, promotion_id, discount,
                 Jsonb({str(key): str(value) for key, value in stock_used.items()})),
            )
            order = cur.fetchone()
            cur.executemany(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, price, comment)
                VALUES (%s, %s, %s, %s, '')
                """,
                [(order["id"], dish_id, quantity, price) for dish_id, quantity, price in positions],
            )
            if stock_used:
                cur.executemany(
                    "UPDATE ingredients SET balance = balance - %s WHERE id = %s",
                    [(amount, ingredient_id) for ingredient_id, amount in stock_used.items()],
                )

    return JsonResponse({"number": order["number"]}, status=201)

@require_http_methods(["GET", "POST"])
def orders_collection(request):
    if request.method == "POST":
        return order_create(request)

    try:
        pizzeria_id = int(request.GET.get("pizzeria_id", ""))
    except ValueError:
        return JsonResponse({"error": "Укажите pizzeria_id"}, status=400)

    return pizzeria_orders(request, pizzeria_id)


@require_GET
def pizzeria_orders(request, pizzeria_id):
    if not request.user.has_perm("orders.view_order") and not local_guest(request):
        return error("Нет доступа к очереди заказов", 403 if request.user.is_authenticated else 401)
    if not positive_integer(pizzeria_id):
        return JsonResponse({"error": "Некорректный pizzeria_id"}, status=400)
    status_id = request.GET.get("status_id")
    if status_id is not None:
        try:
            status_id = int(status_id)
        except ValueError:
            return error("Некорректный status_id")
        if not positive_integer(status_id):
            return error("Некорректный status_id")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT o.number, s.name AS status, o.ordered_at,
                       o.fulfillment_method, o.pickup_location_id,
                       COALESCE((
                           SELECT json_agg(json_build_object(
                               'name', m.name, 'quantity', oi.quantity, 'comment', oi.comment
                           ) ORDER BY oi.id)
                           FROM order_items AS oi
                           JOIN menu_items AS m ON m.id = oi.menu_item_id
                           WHERE oi.order_id = o.id
                       ), '[]'::json) AS items
                FROM orders AS o
                JOIN order_statuses AS s ON s.id = o.status_id
                WHERE o.pizzeria_id = %s AND (%s::bigint IS NULL OR o.status_id = %s)
                ORDER BY o.ordered_at, o.id
                """,
                (pizzeria_id, status_id, status_id),
            )
            orders = cur.fetchall()
    return JsonResponse({"orders": orders})
