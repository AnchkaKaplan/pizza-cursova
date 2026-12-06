from django.db import models
from django.db.models import Q

class Ingredient(models.Model):
    name = models.CharField(max_length=50, unique=True)

    ingredient_count = models.ForeignKey(
        "catalog.IngredientCount",
        on_delete=models.PROTECT,
        related_name="ingredients",
    )
    balance = models.DecimalField(max_digits=10, decimal_places=2)
    min_balance = models.DecimalField(max_digits=10, decimal_places=2)
    bought_price = models.DecimalField(max_digits=10, decimal_places=2)
    expiration_days = models.PositiveIntegerField()
    availability = models.BooleanField(default=True)

    class Meta:
        db_table = "ingredients"
        constraints = [
            models.CheckConstraint(
                condition=Q(balance__gte=0),
                name="ingredients_balance_gte_zero",
            ),
            models.CheckConstraint(
                condition=Q(min_balance__gte=0),
                name="ingredients_min_balance_gte_zero",
            ),
            models.CheckConstraint(
                condition=Q(bought_price__gte=0),
                name="ingredients_bought_price_gte_zero",
            ),
            models.CheckConstraint(
                condition=Q(expiration_days__gt=0),
                name="ingredients_expiration_days_gt_zero",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.balance} {self.ingredient_count.short_name})"