import django.db.models.deletion
from django.db import migrations, models


def split_fulfillment(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    orders = Order.objects.using(schema_editor.connection.alias)
    orders.filter(pickup_location__location_type="counter").update(
        fulfillment_method="takeaway", pickup_location_id=None,
    )
    orders.filter(pickup_location__location_type="table").update(fulfillment_method="dine_in")
    orders.filter(pickup_location__number="legacy_dine_in").update(pickup_location_id=None)
    schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


def combine_fulfillment(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    PickupLocation = apps.get_model("pizzerias", "PickupLocation")
    database = schema_editor.connection.alias
    orders = Order.objects.using(database)
    locations = PickupLocation.objects.using(database)

    for method, number, location_type in (
        ("takeaway", "takeaway", "counter"),
        ("dine_in", "legacy_dine_in", "table"),
    ):
        missing = orders.filter(fulfillment_method=method, pickup_location__isnull=True)
        pizzeria_ids = list(missing.order_by().values_list("pizzeria_id", flat=True).distinct())
        for pizzeria_id in pizzeria_ids:
            location, _ = locations.get_or_create(
                pizzeria_id=pizzeria_id, number=number, defaults={"location_type": location_type},
            )
            missing.filter(pizzeria_id=pizzeria_id).update(pickup_location_id=location.pk)
    schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0002_pickup_location_fulfillment"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="fulfillment_method",
            field=models.CharField(
                max_length=8, choices=[("dine_in", "В зале"), ("takeaway", "Самовывоз")], null=True,
            ),
        ),
        migrations.AlterField(
            model_name="order",
            name="pickup_location",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="orders", to="pizzerias.pickuplocation",
            ),
        ),
        migrations.RunPython(split_fulfillment, combine_fulfillment),
        migrations.AlterField(
            model_name="order",
            name="fulfillment_method",
            field=models.CharField(max_length=8, choices=[("dine_in", "В зале"), ("takeaway", "Самовывоз")]),
        ),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.CheckConstraint(
                condition=models.Q(fulfillment_method="dine_in")
                | models.Q(fulfillment_method="takeaway", pickup_location__isnull=True),
                name="order_valid_fulfillment",
            ),
        ),
    ]
