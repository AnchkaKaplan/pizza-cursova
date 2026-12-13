from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from core.api import error, json_object, permission_required
from .models import Customer, LoyaltyStatus


CUSTOMER_FIELDS = ("first_name", "last_name", "patronymic", "phone", "email")


def customer_data(customer):
    return {
        "id": customer.pk,
        **{field: getattr(customer, field) for field in CUSTOMER_FIELDS},
        "points": customer.points,
        "loyalty_status": customer.loyalty_status.name,
    }


@require_GET
@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({"csrf_token": get_token(request)})


@require_POST
def login_view(request):
    data = json_object(request) or {}
    username, password = data.get("username"), data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return error("Укажите логин и пароль")
    user = authenticate(request, username=username, password=password)
    if user is None:
        return error("Неверный логин или пароль", 401)
    login(request, user)
    return JsonResponse({"username": user.get_username(), "csrf_token": get_token(request)})


@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_GET
def current_user(request):
    if not request.user.is_authenticated:
        return error("Войдите в аккаунт", 401)
    return JsonResponse({"username": request.user.get_username(), "is_staff": request.user.is_staff})


@require_http_methods(["GET", "PATCH"])
def profile(request):
    if not request.user.is_authenticated:
        return error("Войдите в аккаунт", 401)
    customer = Customer.objects.select_related("loyalty_status").filter(user=request.user).first()
    if customer is None:
        return error("Профиль покупателя не найден", 404)
    if request.method == "PATCH":
        data = json_object(request)
        if not data or any(field not in CUSTOMER_FIELDS for field in data):
            return error("Укажите поля профиля")
        for field, value in data.items():
            setattr(customer, field, value)
        try:
            customer.full_clean()
            customer.save(update_fields=set(data) | {"email"})
        except ValidationError as exc:
            return JsonResponse({"errors": exc.message_dict}, status=400)
        except IntegrityError:
            return error("Телефон или email уже используется", 409)
    return JsonResponse(customer_data(customer))


@require_http_methods(["GET", "POST"])
def customers(request):
    if request.method == "POST":
        return create_customer(request)
    return find_customers(request)


@permission_required("customers.view_customer")
def find_customers(request):
    phone = request.GET.get("phone")
    if not phone:
        return error("Укажите номер телефона (phone)")
    found = Customer.objects.select_related("loyalty_status").filter(phone=phone)
    return JsonResponse({"items": [customer_data(customer) for customer in found]})


@permission_required("customers.add_customer")
def create_customer(request):
    data = json_object(request) or {}
    status = LoyaltyStatus.objects.order_by("min_points", "pk").first()
    if status is None:
        return error("Сначала добавьте статус лояльности", 409)
    customer = Customer(
        loyalty_status=status,
        **{field: data[field] for field in CUSTOMER_FIELDS if field in data},
    )
    try:
        customer.full_clean()
        customer.save()
    except ValidationError as exc:
        return JsonResponse({"errors": exc.message_dict}, status=400)
    except IntegrityError:
        return error("Телефон или email уже используется", 409)
    return JsonResponse(customer_data(customer), status=201)
