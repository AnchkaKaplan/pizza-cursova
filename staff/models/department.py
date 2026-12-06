from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=64, unique=True)
    description = models.TextField()

    class Meta:
        db_table = "departments"

    def __str__(self):
        return self.name
