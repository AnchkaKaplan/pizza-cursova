from django.db import models


class MenuItemCategory(models.Model):
    name = models.CharField(max_length=32)
    class Meta:
        db_table = "menu_item_categories"

        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                name="unique_menu_category_type",
            ),
        ]

    def __str__(self):
        return self.name
