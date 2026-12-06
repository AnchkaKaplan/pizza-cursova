from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q
from django.db import models


class Pizzeria(models.Model):
    STATUS_CHOICES = [("open", "Работает"), ("temporarily_closed", "Временно закрыта"), ("closed", "Закрыта")]

    name = models.CharField(max_length=128)
    owner = models.CharField(max_length=128)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=16, validators=[RegexValidator(r"^\+?[0-9]{10,15}\Z", "Введите номер из 10–15 цифр, с плюсом или без него.")])
    email = models.EmailField(blank=True)
    opening_hours = models.CharField(max_length=255)
    opening_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")

    class Meta:
        db_table = "pizzerias"
        constraints = [
            models.CheckConstraint(condition=Q(status__in=["open", "temporarily_closed", "closed"]), name="pizzeria_valid_status"),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.status == "open" and self.opening_date and self.opening_date > timezone.localdate():
            raise ValidationError({"opening_date": "Дата открытия действующей пиццерии не может быть в будущем."})
