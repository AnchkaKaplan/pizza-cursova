from django.urls import path
from .views import order_create, order_detail

urlpatterns = [
    path("<str:number>/", order_detail, name="order-detail"),
    path("", order_create, name="order-create")
]
