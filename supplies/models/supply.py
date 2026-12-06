from decimal import Decimal
from django.db import models


class Supply(models.Model):
    supplier = models.ForeignKey("supplies.Supplier", on_delete=models.PROTECT, related_name="supplies")
    status = models.ForeignKey("supplies.SupplyStatus", on_delete=models.PROTECT, related_name="supplies")
    received_at = models.DateTimeField()
    invoice_number = models.CharField(max_length=64, unique=True)

    class Meta:
        db_table = "supplies"

    def __str__(self):
        return self.invoice_number

    @property
    def total(self):
        return sum((item.quantity * item.price for item in self.items.all()), Decimal("0.00"))
