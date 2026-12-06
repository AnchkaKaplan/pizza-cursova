from django.db.models import Q
from django.db import models


class PickupLocation(models.Model):
    TYPE_CHOICES = [("table", "Стол"), ("counter", "Прилавок")]

    pizzeria = models.ForeignKey("pizzerias.Pizzeria", on_delete=models.PROTECT, related_name="pickup_locations")
    number = models.CharField(max_length=32)
    location_type = models.CharField(max_length=12, choices=TYPE_CHOICES)
    capacity = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = "pickup_locations"
        constraints = [
            models.UniqueConstraint(fields=["pizzeria", "number"], name="pickup_location_unique_number"),
            models.CheckConstraint(condition=Q(location_type__in=["table", "counter"]), name="pickup_location_valid_type"),
        ]

    def __str__(self):
        if self.location_type == "counter":
            return "Прилавок"
        if self.number == "legacy_dine_in":
            return "Стол не указан"
        return f"Стол {self.number}"
