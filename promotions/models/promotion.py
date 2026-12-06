from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q
from django.db.models import F
from django.db import models


class Promotion(models.Model):
    discount_type = models.ForeignKey("promotions.DiscountType", on_delete=models.PROTECT, related_name="promotions")
    name = models.CharField(max_length=128)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    conditions = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "promotions"
        constraints = [
            models.CheckConstraint(condition=Q(discount_value__gt=0), name="promotion_positive_discount"),
            models.CheckConstraint(condition=Q(ends_at__gte=F("starts_at")), name="promotion_valid_period"),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.active and self.ends_at and self.ends_at < timezone.now():
            raise ValidationError({"ends_at": "Срок действия активной акции уже истёк."})

    def is_valid_at(self, when):
        return self.active and self.starts_at <= when <= self.ends_at
