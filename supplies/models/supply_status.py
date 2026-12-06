from django.db import models
from django.db.models import Q


NAMES = ["Ожидается","Получена","Частично получена","Отменена"]


class SupplyStatus(models.Model):
    name = models.CharField(max_length=64, unique=True, choices=[(name, name) for name in NAMES])

    class Meta:
        db_table = "supply_statuses"
        constraints = [
            models.CheckConstraint(condition=Q(name__in=NAMES), name="supply_statuses_valid_name"),
        ]

    def __str__(self):
        return self.name
