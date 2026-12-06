from django.core.management.base import BaseCommand
from product.models import Category, Product

ITEMS = [
    ('Tech', 'Studio headphones', '89.00', 'Over-ear headphones for everyday listening.', 14),
    ('Tech', 'Mechanical keyboard', '119.00', 'Compact keyboard for focused work.', 18),
    ('Home', 'Ceramic mug', '18.00', 'Minimal stoneware for a daily ritual.', 35),
    ('Home', 'Desk lamp', '49.00', 'A warm, simple light for your workspace.', 12),
    ('Lifestyle', 'Everyday backpack', '59.00', 'A practical bag for your daily essentials.', 20),
    ('Lifestyle', 'Notebook set', '16.00', 'Three notebooks for planning and ideas.', 40),
]

class Command(BaseCommand):
    help = 'Create synthetic catalog data without resetting existing stock.'
    def handle(self, *args, **options):
        for category, name, price, description, stock in ITEMS:
            group, _ = Category.objects.get_or_create(name=category)
            Product.objects.get_or_create(name=name, category=group, defaults={'price': price, 'description': description, 'stock_quantity': stock})
        self.stdout.write(self.style.SUCCESS('Demo catalog ready.'))
