from django.db import models

class MenuItemType(models.Model):
    name = models.CharField(max_length=32)
    class Meta:
        db_table = "menu_item_types"

        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                name="unique_menu_item_type",
            ),
        ]

    def __str__(self):
        return self.name