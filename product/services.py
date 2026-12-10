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

@transaction.atomic
def place_checkout(*, user, cart, reference):
    """Validate all lines and reserve stock atomically; repeated references are safe."""
    from decimal import Decimal
    from .models import Checkout, CheckoutLine
    from django.db import IntegrityError

    existing = Checkout.objects.filter(reference=reference, user=user).first()
    if existing:
        return existing
    if not cart:
        raise ValidationError('Your bag is empty.')
    # Lock rows in a stable order on PostgreSQL, and use conditional updates for
    # correctness on databases that do not support SELECT FOR UPDATE.
    ids = sorted(int(pk) for pk in cart)
    products = {p.pk: p for p in Product.objects.select_for_update().filter(pk__in=ids).order_by('pk')}
    # Another request using this reference may have completed while waiting
    # for the inventory locks. Return its order before validating stock again.
    existing = Checkout.objects.filter(reference=reference, user=user).first()
    if existing:
        return existing
    if len(products) != len(ids):
        raise ValidationError('A product in your bag is no longer available.')
    total = Decimal('0.00')
    lines = []
    for pk in ids:
        quantity = cart[str(pk)]
        product = products[pk]
        if not isinstance(quantity, int) or quantity < 1 or quantity > product.stock_quantity:
            raise ValidationError(f'Not enough stock available for {product.name}. Please update your bag.')
        total += product.price * quantity
        lines.append((product, quantity))
    # Creating the unique reference before stock updates makes duplicate requests
    # fail without creating a second reservation. The whole transaction rolls back.
    try:
        with transaction.atomic():
            checkout = Checkout.objects.create(user=user, reference=reference, total=total)
    except IntegrityError:
        existing = Checkout.objects.filter(reference=reference, user=user).first()
        if existing:
            return existing
        raise ValidationError('This checkout reference is unavailable. Please try again.')
    for product, quantity in lines:
        updated = Product.objects.filter(pk=product.pk, stock_quantity__gte=quantity).update(stock_quantity=F('stock_quantity') - quantity)
        if not updated:
            raise ValidationError(f'Not enough stock available for {product.name}. Please update your bag.')
        CheckoutLine.objects.create(checkout=checkout, product=product, name=product.name, unit_price=product.price, quantity=quantity)
    return checkout
