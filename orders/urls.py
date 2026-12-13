from django.urls import path
from .views import order_detail, orders_collection, pizzeria_orders
from .workflow import cancel_order, change_status

urlpatterns = [
    path("<str:number>/status/", change_status, name="order-status"),
    path("<str:number>/cancel/", cancel_order, name="order-cancel"),
    path("<str:number>/", order_detail, name="order-detail"),
    path("", orders_collection, name="order-create"),
    path("pizzerias/<int:pizzeria_id>/orders/", pizzeria_orders, name="get-pizzeria-orders"),

]
