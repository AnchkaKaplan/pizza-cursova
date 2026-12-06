from django.db import models


class Position(models.Model):
    name = models.CharField(max_length=64, unique=True)
    description = models.TextField()

    class Meta:
        db_table = "positions"

    def __str__(self):
        return self.name
