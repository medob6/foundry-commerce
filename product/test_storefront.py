from decimal import Decimal
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.exceptions import ValidationError
from .models import Category, Checkout, Order, Product
from .services import place_checkout


class StorefrontTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('customer', password='StrongPassword123!')
        self.other = get_user_model().objects.create_user('other', password='StrongPassword123!')
        category = Category.objects.create(name='T-shirts')
        self.first = Product.objects.create(category=category, name='First tee', price='20.00', stock_quantity=3, description='A tee')
        self.second = Product.objects.create(category=category, name='Second tee', price='15.00', stock_quantity=4, description='Another tee')

    def test_bag_updates_and_server_calculated_checkout(self):
        self.client.post(reverse('bag_update', args=[self.first.pk]), {'action': 'add', 'quantity': 2})
        self.client.post(reverse('bag_update', args=[self.second.pk]), {'action': 'add', 'quantity': 1})
        self.assertContains(self.client.get(reverse('bag')), '$55.00')
        self.client.force_login(self.user)
        response = self.client.get(reverse('checkout'))
        reference = response.context['reference']
        response = self.client.post(reverse('checkout'), {'reference': reference, 'total': '0.01'})
        order = Checkout.objects.get()
        self.assertRedirects(response, reverse('order_detail', args=[order.pk]))
        self.assertEqual(order.total, Decimal('55.00'))
        self.assertEqual(order.lines.count(), 2)
        self.first.refresh_from_db()
        self.assertEqual(self.first.stock_quantity, 1)
        self.client.post(reverse('checkout'), {'reference': reference})
        self.first.refresh_from_db()
        self.assertEqual(self.first.stock_quantity, 1)
        self.assertEqual(Checkout.objects.count(), 1)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.pk])).status_code, 404)

    def test_stock_failure_rolls_back_all_lines(self):
        with self.assertRaises(ValidationError):
            place_checkout(user=self.user, cart={str(self.first.pk): 1, str(self.second.pk): 5}, reference=uuid4())
        self.first.refresh_from_db()
        self.assertEqual(self.first.stock_quantity, 3)
        self.assertFalse(Checkout.objects.exists())

    def test_cart_quantity_and_removal(self):
        url = reverse('bag_update', args=[self.first.pk])
        self.client.post(url, {'quantity': 9})
        self.assertContains(self.client.get(reverse('bag')), 'YOUR BAG IS EMPTY')
        self.client.post(url, {'quantity': 2})
        self.client.post(url, {'quantity': 0})
        self.assertContains(self.client.get(reverse('bag')), 'YOUR BAG IS EMPTY')
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_search_filter_and_authentication(self):
        self.assertContains(self.client.get(reverse('shop'), {'q': 'First'}), 'First tee')
        self.assertNotContains(self.client.get(reverse('shop'), {'q': 'First'}), 'Second tee')
        self.assertEqual(self.client.get(reverse('orders')).status_code, 302)
        self.assertEqual(self.client.get(reverse('checkout')).status_code, 302)

    def test_legacy_order_history_is_owner_scoped(self):
        order = Order.objects.create(user=self.user, product=self.first, quantity=1)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('orders')), 'First tee')
        self.assertEqual(self.client.get(reverse('legacy_order_detail', args=[order.pk])).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('legacy_order_detail', args=[order.pk])).status_code, 404)

    def test_seed_preserves_existing_stock(self):
        call_command('seed_demo', verbosity=0)
        product = Product.objects.get(name='Foundry Heavyweight Tee')
        product.stock_quantity = 1
        product.save()
        call_command('seed_demo', verbosity=0)
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 1)
        self.assertEqual(Product.objects.filter(name='Foundry Heavyweight Tee').count(), 1)


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import close_old_connections
from django.test import TransactionTestCase, skipUnlessDBFeature


class ConcurrentCheckoutTests(TransactionTestCase):
    @skipUnlessDBFeature('has_select_for_update')
    def test_concurrent_checkouts_cannot_oversell(self):
        category = Category.objects.create(name='Caps')
        product = Product.objects.create(category=category, name='Last cap', price='30.00', stock_quantity=1, description='Cap')
        users = [get_user_model().objects.create_user(f'customer{i}') for i in range(2)]
        barrier = Barrier(2)

        def purchase(user_id):
            close_old_connections()
            try:
                user = get_user_model().objects.get(pk=user_id)
                barrier.wait(timeout=10)
                try:
                    place_checkout(user=user, cart={str(product.pk): 1}, reference=uuid4())
                    return 'success'
                except ValidationError:
                    return 'out of stock'
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(purchase, [user.pk for user in users]))
        product.refresh_from_db()
        self.assertCountEqual(results, ['success', 'out of stock'])
        self.assertEqual(product.stock_quantity, 0)
        self.assertEqual(Checkout.objects.count(), 1)
