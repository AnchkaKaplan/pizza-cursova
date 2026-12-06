from django.core.validators import RegexValidator
from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=128, unique=True)
    contact_name = models.CharField(max_length=128, blank=True)
    phone = models.CharField(max_length=16, validators=[RegexValidator(r"^\+?[0-9]{10,15}\Z", "Введите номер из 10–15 цифр, с плюсом или без него.")])
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        db_table = "suppliers"

    def __str__(self):
        return self.name
