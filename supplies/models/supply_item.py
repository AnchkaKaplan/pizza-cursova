from django.db.models import Q
from django.db import models


class SupplyItem(models.Model):
    supply = models.ForeignKey("supplies.Supply", on_delete=models.CASCADE, related_name="items")
    ingredient = models.ForeignKey("catalog.Ingredient", on_delete=models.PROTECT, related_name="supply_items")
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "supply_items"
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="supply_item_positive_quantity"),
            models.CheckConstraint(condition=Q(price__gte=0), name="supply_item_nonnegative_price"),
        ]

    def __str__(self):
        return f"{self.ingredient.name} × {self.quantity}"
