from django.db import models


class MenuItemImage(models.Model):
    menu_item = models.ForeignKey("catalog.MenuItem", on_delete=models.CASCADE, related_name="images")
    image_path = models.CharField(max_length=255)
    is_main = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "menu_item_images"

    def __str__(self):
        return self.image_path
