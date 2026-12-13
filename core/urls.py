"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from catalog import resources
from customers import views as customer_views
from orders import workflow
from supplies import views as supply_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/pizzerias/', include('catalog.urls')),
    path('api/orders/', include('orders.urls')),
    path('api/order-statuses/', workflow.order_statuses),
    path('api/auth/csrf/', customer_views.csrf_token),
    path('api/auth/login/', customer_views.login_view),
    path('api/auth/logout/', customer_views.logout_view),
    path('api/auth/me/', customer_views.current_user),
    path('api/me/', customer_views.profile),
    path('api/me/orders/', workflow.my_orders),
    path('api/customers/', customer_views.customers),
    path('api/ingredients/', resources.ingredients),
    path('api/promotions/', resources.promotions),
    path('api/suppliers/', supply_views.suppliers),
    path('api/supplies/', supply_views.supplies),
    path('api/supplies/<int:supply_id>/', supply_views.supply_detail),
    path('api/supplies/<int:supply_id>/receive/', supply_views.receive_supply),
    path('api/reports/sales/', resources.sales_report),
    path('api/reports/food-cost/', resources.food_cost_report),
]
