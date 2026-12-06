import django.db.models.deletion
from django.db import migrations, models


def assign_pickup_locations(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    Pizzeria = apps.get_model("pizzerias", "Pizzeria")
    PickupLocation = apps.get_model("pizzerias", "PickupLocation")
    database = schema_editor.connection.alias
    locations = PickupLocation.objects.using(database)

    for pizzeria_id in Pizzeria.objects.using(database).values_list("pk", flat=True).iterator():
        locations.bulk_create(
            [
                PickupLocation(pizzeria_id=pizzeria_id, number=str(number), location_type="table")
                for number in range(1, 11)
            ],
            ignore_conflicts=True,
        )
        takeaway, _ = locations.get_or_create(
            pizzeria_id=pizzeria_id, number="takeaway", location_type="counter",
        )
        orders = Order.objects.using(database).filter(pizzeria_id=pizzeria_id)
        orders.filter(fulfillment_method="takeaway").update(pickup_location_id=takeaway.pk)

        without_table = orders.filter(fulfillment_method="dine_in").exclude(
            pickup_location__pizzeria_id=pizzeria_id,
            pickup_location__location_type="table",
        )
        if without_table.exists():
            unknown_table, _ = locations.get_or_create(
                pizzeria_id=pizzeria_id, number="legacy_dine_in", location_type="table",
            )
            without_table.update(pickup_location_id=unknown_table.pk)

    schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


def restore_fulfillment_method(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    orders = Order.objects.using(schema_editor.connection.alias)
    orders.filter(pickup_location__location_type="table").update(fulfillment_method="dine_in")
    orders.filter(pickup_location__location_type="counter").update(fulfillment_method="takeaway")
    schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="order", name="order_valid_fulfillment"),
        migrations.AlterField(
            model_name="order",
            name="fulfillment_method",
            field=models.CharField(
                choices=[("dine_in", "В зале"), ("takeaway", "Самовывоз")],
                max_length=8,
                null=True,
            ),
        ),
        migrations.RunPython(assign_pickup_locations, restore_fulfillment_method),
        migrations.AlterField(
            model_name="order",
            name="pickup_location",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="orders",
                to="pizzerias.pickuplocation",
            ),
        ),
        migrations.RemoveField(model_name="order", name="fulfillment_method"),
    ]
