from django.core.validators import RegexValidator
from django.utils import timezone
from django.db import models
from django.conf import settings

class Customer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="customer_profile",)
    loyalty_status = models.ForeignKey("customers.LoyaltyStatus", on_delete=models.PROTECT, related_name="customers")
    first_name = models.CharField(max_length=64)
    last_name = models.CharField(max_length=64)
    patronymic = models.CharField(max_length=64, blank=True)
    phone = models.CharField(max_length=16, unique=True, validators=[RegexValidator(r"^\+?[0-9]{10,15}\Z", "Введите номер из 10–15 цифр, с плюсом или без него.")])
    email = models.EmailField(unique=True, null=True, blank=True)
    registered_on = models.DateField(default=timezone.localdate)
    points = models.PositiveIntegerField(default=0)
    birth_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "customers"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def clean(self):
        super().clean()
        self.email = self.email or None
