from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class OrderItem(models.Model):
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey("catalog.MenuItem", on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    comment = models.TextField(blank=True)

    class Meta:
        db_table = "order_items"
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="order_item_positive_quantity"),
        ]

    def __str__(self):
        return f"{self.menu_item.name} × {self.quantity}"

    @property
    def total(self):
        return self.quantity * self.price

    def clean(self):
        super().clean()
        if self.menu_item_id and self._state.adding and not self.menu_item.availability:
            raise ValidationError({"menu_item": "Блюдо сейчас недоступно."})
