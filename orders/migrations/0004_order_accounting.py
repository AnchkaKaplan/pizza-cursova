from django.db import migrations, models


def seed_statuses(apps, schema_editor):
    OrderStatus = apps.get_model("orders", "OrderStatus")
    for name in ("Принят", "В приготовлении", "Готов", "Выдан", "Отменён"):
        OrderStatus.objects.using(schema_editor.connection.alias).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("orders", "0003_restore_fulfillment_method")]
    operations = [
        migrations.AddField(
            model_name="order", name="discount_amount",
            field=models.DecimalField(max_digits=30, decimal_places=2, default=0),
        ),
        migrations.AddField(
            model_name="order", name="stock_used",
            field=models.JSONField(default=dict, editable=False),
        ),
        migrations.RunPython(seed_statuses, migrations.RunPython.noop),
    ]
