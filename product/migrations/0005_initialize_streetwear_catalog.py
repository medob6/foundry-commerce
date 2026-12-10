"""Add the initial synthetic catalog without changing existing records.

The catalog is frozen here so future seed-command changes cannot alter this migration.
"""
from django.db import migrations

ITEMS = [
    ('T-shirts', 'Foundry Heavyweight Tee', '38.00', 'tee', 32),
    ('T-shirts', 'Everyday Box Tee', '36.00', 'tee', 24),
    ('T-shirts', 'Studio Oversized Tee', '42.00', 'tee', 18),
    ('T-shirts', 'Standard Issue Tee', '34.00', 'tee', 27),
    ('T-shirts', 'Concrete Cotton Tee', '40.00', 'tee', 14),
    ('T-shirts', 'After Hours Tee', '38.00', 'tee', 22),
    ('Hoodies', 'Foundry Heavyweight Hoodie', '88.00', 'hoodie', 15),
    ('Hoodies', 'Everyday Pullover Hoodie', '82.00', 'hoodie', 20),
    ('Hoodies', 'Studio Fleece Hoodie', '92.00', 'hoodie', 12),
    ('Hoodies', 'Concrete Wash Hoodie', '90.00', 'hoodie', 16),
    ('Hoodies', 'After Hours Hoodie', '86.00', 'hoodie', 11),
    ('Sweatshirts', 'Foundry Crew Sweatshirt', '72.00', 'sweatshirt', 18),
    ('Sweatshirts', 'Everyday Crewneck', '68.00', 'sweatshirt', 20),
    ('Sweatshirts', 'Studio Fleece Crew', '76.00', 'sweatshirt', 14),
    ('Sweatshirts', 'Standard Issue Crew', '70.00', 'sweatshirt', 22),
    ('Caps', 'Foundry Six Panel Cap', '32.00', 'cap', 25),
    ('Caps', 'Everyday Cotton Cap', '30.00', 'cap', 19),
    ('Caps', 'Studio Low Profile Cap', '34.00', 'cap', 16),
    ('Caps', 'After Hours Cap', '32.00', 'cap', 18),
    ('Accessories', 'Everyday Canvas Tote', '28.00', 'tote', 25),
    ('Accessories', 'Foundry Knit Beanie', '26.00', 'beanie', 20),
    ('Accessories', 'Standard Crew Socks', '16.00', 'socks', 32),
    ('Accessories', 'Everyday Crossbody Bag', '48.00', 'bag', 12),
    ('Accessories', 'Studio Canvas Tote', '30.00', 'tote', 16),
]

DESCRIPTIONS = {
    'T-shirts': 'A relaxed everyday tee with a comfortable, heavyweight feel. An easy foundation for any rotation.',
    'Hoodies': 'A relaxed pullover with a soft fleece feel and an easy shape for cooler days.',
    'Sweatshirts': 'A comfortable crewneck layer with a clean silhouette and an everyday fit.',
    'Caps': 'A low-profile cap with a clean, understated shape for everyday wear.',
    'Accessories': 'A practical everyday accessory to complete your rotation.',
}



def initialize_catalog(apps, schema_editor):
    Category = apps.get_model('product', 'Category')
    Product = apps.get_model('product', 'Product')
    alias = schema_editor.connection.alias
    categories = Category.objects.using(alias)
    products = Product.objects.using(alias)
    for category, name, price, image, stock in ITEMS:
        # Category names were never unique. Preserve duplicates and avoid creating
        # a second matching product if it lives under any same-named category.
        group = categories.filter(name=category).order_by('pk').first()
        if group is None:
            group = categories.create(name=category)
        if not products.filter(name=name, category__name=category).exists():
            products.create(
                category=group, name=name, price=price,
                description=DESCRIPTIONS[category], stock_quantity=stock,
                image_url=f'/static/product/images/{image}.webp',
            )


class Migration(migrations.Migration):
    dependencies = [('product', '0004_checkout_checkoutline')]
    # Intentionally do not delete catalog records on rollback: they may have
    # acquired inventory changes or order references since initialization.
    operations = [migrations.RunPython(initialize_catalog, migrations.RunPython.noop)]
