from django.db import models
from django.db.models import Q


class MenuItemIngredient(models.Model):
    menu_item = models.ForeignKey(
        "catalog.MenuItem",
        on_delete=models.CASCADE,
        related_name="ingredients"
    )
    ingredient = models.ForeignKey(
        "catalog.Ingredient",
        on_delete=models.PROTECT,
        related_name="menu_items"
    )
    count = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "menu_item_ingredients"
        constraints = [
            models.CheckConstraint(
                condition=Q(count__gt=0),
                name="menu_item_ingredient_count_gt_zero",
            ),
        ]

    def __str__(self):
        return f"{self.ingredient} — {self.count}"
