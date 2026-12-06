from django.db import models


class IngredientCount(models.Model):
    name = models.CharField(max_length=32)
    short_name = models.CharField(max_length=8)
    class Meta:
        db_table = "ingredients_counts"

        constraints = [
            models.UniqueConstraint(
                fields=["name", "short_name"],
                name="unique_ingredient_count",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.short_name}"