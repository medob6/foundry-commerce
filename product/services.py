from django.db import transaction
from django.db.models import F
from rest_framework.exceptions import ValidationError
from .models import Order, Product

@transaction.atomic
def place_order(*, user, product, quantity):
    if quantity < 1:
        raise ValidationError({'quantity': 'Quantity must be at least one.'})
    # A conditional SQL UPDATE avoids a read-modify-write stock race.
    updated = Product.objects.filter(pk=product.pk, stock_quantity__gte=quantity).update(
        stock_quantity=F('stock_quantity') - quantity)
    if not updated:
        raise ValidationError({'quantity': 'Not enough stock available.'})
    return Order.objects.create(user=user, product=product, quantity=quantity)
