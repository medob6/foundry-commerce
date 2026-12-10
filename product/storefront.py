from decimal import Decimal
from uuid import UUID, uuid4

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from rest_framework.exceptions import ValidationError

from .models import Category, Checkout, Order, Product
from .services import place_checkout


def cart_data(request):
    cart = request.session.get('cart', {})
    products = Product.objects.filter(pk__in=cart).select_related('category')
    lines = [{'product': p, 'quantity': cart[str(p.pk)], 'subtotal': p.price * cart[str(p.pk)]} for p in products]
    return lines, sum((line['subtotal'] for line in lines), Decimal('0.00'))


def context(request, **kwargs):
    lines, total = cart_data(request)
    return {'bag_count': sum(line['quantity'] for line in lines), 'bag_lines': lines, 'bag_total': total, **kwargs}


def home(request):
    catalog = Product.objects.select_related('category')
    featured = []
    for category in ('T-shirts', 'Hoodies', 'Sweatshirts', 'Caps', 'Accessories'):
        product = catalog.filter(category__name=category).order_by('-created_date', '-id').first()
        if product:
            featured.append(product)
    featured.extend(catalog.exclude(pk__in=[p.pk for p in featured]).order_by('-created_date', '-id')[:8 - len(featured)])
    return render(request, 'product/home.html', context(request, products=featured))


def shop(request):
    products = Product.objects.select_related('category').all()
    search = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    if search:
        products = products.filter(Q(name__icontains=search) | Q(description__icontains=search) | Q(category__name__icontains=search))
    if category:
        products = products.filter(category__name__iexact=category)
    ordering = request.GET.get('sort', 'newest')
    products = products.order_by({'price': 'price', '-price': '-price', 'name': 'name'}.get(ordering, '-created_date'), 'id')
    page = Paginator(products, 12).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'product/shop.html', context(request, page=page, categories=Category.objects.order_by('name'), search=search, selected_category=category, sort=ordering, query=params.urlencode()))


def detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    return render(request, 'product/detail.html', context(request, product=product))


def collections(request):
    return render(request, 'product/collections.html', context(request))


def about(request):
    return render(request, 'product/about.html', context(request))


def bag(request):
    return render(request, 'product/bag.html', context(request))


@require_POST
def bag_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get('cart', {})
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (TypeError, ValueError):
        messages.error(request, 'Enter a valid quantity.')
        return redirect('bag')
    if request.POST.get('action') == 'add':
        quantity += cart.get(str(pk), 0)
    if quantity <= 0:
        cart.pop(str(pk), None)
        messages.success(request, 'Item removed from your bag.')
    elif quantity > product.stock_quantity:
        messages.error(request, f'Only {product.stock_quantity} available for {product.name}.')
    else:
        cart[str(pk)] = quantity
        messages.success(request, 'Your bag has been updated.')
    request.session['cart'] = cart
    return redirect('bag')


@login_required
def checkout(request):
    if request.method == 'POST':
        try:
            reference = UUID(request.POST.get('reference', ''))
        except (ValueError, TypeError, AttributeError):
            messages.error(request, 'Invalid checkout reference. Please try again.')
            return redirect('checkout')
        if str(reference) != request.session.get('checkout_reference'):
            existing = Checkout.objects.filter(user=request.user, reference=reference).first()
            if existing:
                return redirect('order_detail', pk=existing.pk)
            messages.error(request, 'This checkout has expired. Please try again.')
            return redirect('checkout')
        try:
            order = place_checkout(user=request.user, cart=request.session.get('cart', {}), reference=reference)
        except ValidationError as exc:
            messages.error(request, ' '.join(str(item) for item in exc.detail))
            return redirect('bag')
        request.session['cart'] = {}
        request.session.pop('checkout_reference', None)
        return redirect('order_detail', pk=order.pk)
    if not request.session.get('cart'):
        return redirect('bag')
    request.session.setdefault('checkout_reference', str(uuid4()))
    return render(request, 'product/checkout.html', context(request, reference=request.session['checkout_reference']))


def register(request):
    if request.user.is_authenticated:
        return redirect('account')
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        next_url = request.POST.get('next', '')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
            return redirect(next_url)
        return redirect('account')
    return render(request, 'registration/register.html', context(request, form=form, next=request.POST.get('next', request.GET.get('next', ''))))


@login_required
def account(request):
    return render(request, 'product/account.html', context(request, orders=request.user.checkouts.all()[:5]))


@login_required
def orders(request):
    return render(request, 'product/orders.html', context(request, orders=request.user.checkouts.all(), legacy_orders=Order.objects.filter(user=request.user).select_related('product').order_by('-ordered_at')))


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Checkout.objects.prefetch_related('lines'), pk=pk, user=request.user)
    return render(request, 'product/order_detail.html', context(request, order=order))


@login_required
def legacy_order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('product'), pk=pk, user=request.user)
    return render(request, 'product/legacy_order_detail.html', context(request, order=order))
