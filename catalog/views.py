from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from core.db import get_connection


@require_GET
def menu_list(request, pizzeria_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, price
                FROM menu_items
                WHERE pizzeria_id = %s AND availability = TRUE
                ORDER BY name, id
                """,
                (pizzeria_id,),
            )
            items = cur.fetchall()

    return JsonResponse({"items": items})


@require_GET
def pizzeria_list(request):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, address, status
                FROM pizzerias
                """
            )
            pizzerias = cur.fetchall()
    return JsonResponse({'pizzerias': pizzerias})
    

@require_GET
def menu_item_detail(request, pizzeria_id, item_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, price, availability
                FROM menu_items
                WHERE pizzeria_id = %s AND id = %s
                """,
                (pizzeria_id, item_id),
            )
            item = cur.fetchone()
            if item is None:
                return JsonResponse({"error":"Блюдо не найдено"}, status=404)

            cur.execute(
                """
                SELECT i.name, recipe.count AS amount, u.short_name AS unit
                FROM menu_item_ingredients AS recipe
                JOIN ingredients AS i ON i.id = recipe.ingredient_id
                JOIN ingredients_counts AS u ON u.id = i.ingredient_count_id
                WHERE recipe.menu_item_id = %s
                ORDER BY i.name
                """,
                (item_id,),
            )
            item["ingredients"] = cur.fetchall()
        return JsonResponse(item)