from django.db import models


class LoyaltyStatus(models.Model):
    name = models.CharField(max_length=64, unique=True)
    min_points = models.PositiveIntegerField(null=True, blank=True, unique=True)
    privileges = models.TextField()

    class Meta:
        db_table = "loyalty_statuses"

    def __str__(self):
        return self.name
