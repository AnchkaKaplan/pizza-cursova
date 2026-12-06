from datetime import timedelta
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class MenuItem(models.Model):
    pizzeria = models.ForeignKey(
        "pizzerias.Pizzeria",
        on_delete=models.PROTECT,
        related_name="menu_items",
    )
    menu_item_type = models.ForeignKey(
        "catalog.MenuItemType",
        on_delete=models.PROTECT,
        related_name="menu_items",
    )
    menu_item_category = models.ForeignKey(
        "catalog.MenuItemCategory",
        on_delete=models.PROTECT,
        related_name="menu_items",
        null=True,
        blank=True
    )
    name = models.CharField(max_length=64)

    # Цена > 0 рассчитывается из себестоиомсти пртодуктов + процент надбавки
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )

    # Себестоимость >= 0
    cost_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    # Время приготовления > 0 (минимум 1 секунда для валидатора)
    cooking_time = models.DurationField(
        validators=[MinValueValidator(timedelta(seconds=1))],
    )

    availability = models.BooleanField(default=True) #наличие считасется из налимчия всех ингридиентов
    percentage_markup = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        db_table = "menu_items"
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name="menu_item_price_gt_zero",
            ),
            models.CheckConstraint(
                condition=Q(cost_price__gte=0),
                name="menu_item_cost_price_gte_zero",
            ),
            models.CheckConstraint(
                condition=Q(cooking_time__gt=timedelta(seconds=0)),
                name="menu_item_cooking_time_gt_zero",
            ),
        ]
