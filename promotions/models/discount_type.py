from django.db import models
from django.db.models import Q


NAMES = ["Процент","Фиксированная сумма","Подарок"]


class DiscountType(models.Model):
    name = models.CharField(max_length=64, unique=True, choices=[(name, name) for name in NAMES])

    class Meta:
        db_table = "discount_types"
        constraints = [
            models.CheckConstraint(condition=Q(name__in=NAMES), name="discount_types_valid_name"),
        ]

    def __str__(self):
        return self.name
