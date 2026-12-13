from django.contrib import admin
from django.contrib.auth.hashers import make_password

from customers.models import Customer, LoyaltyStatus
from pizzerias.models import PickupLocation, Pizzeria
from promotions.models import DiscountType, Promotion
from staff.models import Department, Employee, EmployeePhone, Position

from .models import (
    Ingredient, IngredientCount, MenuItem, MenuItemCategory, MenuItemIngredient, MenuItemType,
)


admin.site.register([
    Customer, LoyaltyStatus, PickupLocation, Pizzeria, DiscountType, Promotion,
    Department, Position, Ingredient, IngredientCount, MenuItem,
    MenuItemCategory, MenuItemIngredient, MenuItemType,
])


class EmployeePhoneInline(admin.TabularInline):
    model = EmployeePhone
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    exclude = ("password_hash",)
    inlines = [EmployeePhoneInline]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.password_hash = make_password(None)
        super().save_model(request, obj, form, change)
