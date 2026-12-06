from django.core.validators import RegexValidator
from django.db import models


class EmployeePhone(models.Model):
    employee = models.ForeignKey("staff.Employee", on_delete=models.CASCADE, related_name="phones")
    phone = models.CharField(max_length=16, validators=[RegexValidator(r"^\+?[0-9]{10,15}\Z", "Введите номер из 10–15 цифр, с плюсом или без него.")])

    class Meta:
        db_table = "employee_phones"
        constraints = [
            models.UniqueConstraint(fields=["employee", "phone"], name="employee_unique_phone"),
        ]

    def __str__(self):
        return self.phone
