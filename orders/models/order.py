from uuid import uuid4
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q
from django.db import models


def generate_order_number():
    return uuid4().hex


class Order(models.Model):
    FULFILLMENT_CHOICES = [("dine_in", "В зале"), ("takeaway", "Самовывоз")]

    number = models.CharField(max_length=32, unique=True, default=generate_order_number, editable=False)
    pizzeria = models.ForeignKey("pizzerias.Pizzeria", on_delete=models.PROTECT, related_name="orders")
    customer = models.ForeignKey("customers.Customer", on_delete=models.SET_NULL, related_name="orders", null=True, blank=True)
    employee = models.ForeignKey("staff.Employee", on_delete=models.PROTECT, related_name="orders")
    status = models.ForeignKey("orders.OrderStatus", on_delete=models.PROTECT, related_name="orders")
    pickup_location = models.ForeignKey("pizzerias.PickupLocation", on_delete=models.PROTECT, related_name="orders", null=True, blank=True)
    promotion = models.ForeignKey("promotions.Promotion", on_delete=models.PROTECT, related_name="orders", null=True, blank=True)
    ordered_at = models.DateTimeField(default=timezone.now)
    served_at = models.DateTimeField(null=True, blank=True)
    fulfillment_method = models.CharField(max_length=8, choices=FULFILLMENT_CHOICES)

    class Meta:
        db_table = "orders"
        constraints = [
            models.CheckConstraint(condition=Q(fulfillment_method__in=["dine_in", "takeaway"]), name="order_valid_fulfillment"),
        ]

    def __str__(self):
        return self.number

    def clean(self):
        super().clean()
        errors = {}

        if self.ordered_at and self.ordered_at > timezone.now():
            errors["ordered_at"] = "Время заказа не может быть в будущем."

        if self.status_id and self.status.name == "Выдан" and not self.served_at:
            errors["served_at"] = "Укажите время выдачи заказа."

        if self.pizzeria_id and self.pizzeria.status != "open" and self._state.adding:
            errors["pizzeria"] = "Пиццерия сейчас не принимает заказы."

        if self.employee_id and self.employee.pizzeria_id != self.pizzeria_id:
            errors["employee"] = "Сотрудник должен работать в пиццерии заказа."

        if self.pickup_location_id:
            location = self.pickup_location
            if location.pizzeria_id != self.pizzeria_id:
                errors["pickup_location"] = "Выберите место выдачи в пиццерии заказа."
            elif location.location_type == "table" and self.fulfillment_method != "dine_in":
                errors["pickup_location"] = "Стол можно указать только для заказа в зале."

        if self.promotion_id and self.ordered_at and self._state.adding:
            if not self.promotion.is_valid_at(self.ordered_at):
                errors["promotion"] = "Акция не действует на момент заказа."

        if errors:
            raise ValidationError(errors)
