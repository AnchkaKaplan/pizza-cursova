from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Q
from django.db import models


class Employee(models.Model):
    STATUS_CHOICES = [("working", "Работает"), ("on_leave", "В отпуске"), ("dismissed", "Уволен")]

    pizzeria = models.ForeignKey("pizzerias.Pizzeria", on_delete=models.PROTECT, related_name="employees")
    position = models.ForeignKey("staff.Position", on_delete=models.PROTECT, related_name="employees")
    department = models.ForeignKey("staff.Department", on_delete=models.PROTECT, related_name="employees")
    first_name = models.CharField(max_length=64)
    last_name = models.CharField(max_length=64)
    patronymic = models.CharField(max_length=64, blank=True)
    hired_on = models.DateField()
    login = models.CharField(max_length=64, unique=True)
    password_hash = models.CharField(max_length=128)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="working")
    dismissed_on = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "employees"
        constraints = [
            models.CheckConstraint(condition=Q(status__in=["working", "on_leave", "dismissed"]), name="employee_valid_status"),
            models.CheckConstraint(condition=Q(dismissed_on__isnull=True) | Q(status="dismissed"), name="employee_dismissal_date_matches_status"),
        ]

    def __str__(self):
        return self.login

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password, hasher="pbkdf2_sha256")

    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)
