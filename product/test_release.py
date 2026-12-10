from importlib import import_module
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .models import Category, Order, Product


class AuthThrottleTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @patch('product.throttling.time', return_value=3600)
    def test_login_rate_limit_and_reset(self, clock):
        url = reverse('login')
        self.assertEqual(self.client.get(url).status_code, 200)
        for _ in range(10):
            self.assertEqual(self.client.post(url, {'username': 'missing', 'password': 'wrong'}).status_code, 200)
        response = self.client.post(url, {'username': 'missing', 'password': 'wrong'})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response['Retry-After'], '60')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {}, REMOTE_ADDR='192.0.2.2').status_code, 200)
        clock.return_value = 3660
        self.assertEqual(self.client.post(url, {}).status_code, 200)

    @patch('product.throttling.time', return_value=7200)
    def test_registration_has_separate_limit(self, clock):
        url = reverse('register')
        for _ in range(5):
            self.assertEqual(self.client.post(url, {}).status_code, 200)
        response = self.client.post(url, {})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response['Retry-After'], '3600')
        self.assertEqual(self.client.post(reverse('login'), {}).status_code, 200)
        self.assertEqual(self.client.post(url, {}, REMOTE_ADDR='192.0.2.2').status_code, 200)
        clock.return_value = 10800
        self.assertEqual(self.client.post(url, {}).status_code, 200)


class LegacyImageTests(TestCase):
    def test_imageless_legacy_product_uses_neutral_state_in_catalog_detail_and_bag(self):
        category = Category.objects.create(name='Tech')
        product = Product.objects.create(category=category, name='Mechanical keyboard', price='99.00', stock_quantity=2, description='Keyboard')
        for url in (reverse('shop') + '?q=Mechanical', reverse('product_detail', args=[product.pk])):
            response = self.client.get(url)
            self.assertContains(response, 'IMAGE UNAVAILABLE')
            self.assertNotContains(response, '/static/product/images/tee.webp')
        self.client.post(reverse('bag_update', args=[product.pk]), {'quantity': 1})
        response = self.client.get(reverse('bag'))
        self.assertContains(response, 'IMAGE UNAVAILABLE')
        self.assertNotContains(response, '/static/product/images/tee.webp')
        api_response = self.client.get(reverse('product-detail', args=[product.pk]))
        self.assertEqual(api_response.json()['image_url'], '')

    def test_migration_populates_catalog_in_test_database(self):
        self.assertTrue(Product.objects.filter(name='Foundry Heavyweight Tee', category__name='T-shirts').exists())


class CatalogMigrationTests(TransactionTestCase):
    def test_historical_migration_preserves_existing_data_and_is_idempotent(self):
        migration = import_module('product.migrations.0005_initialize_streetwear_catalog')
        # Run a real upgrade from the previous migration, with duplicate category
        # names and a matching item in the second category.
        executor = MigrationExecutor(connection)
        executor.migrate([('product', '0004_checkout_checkoutline')])
        Product.objects.filter(name__in=[row[1] for row in migration.ITEMS]).delete()
        category = Category.objects.create(name='T-shirts')
        existing = Product.objects.create(category=category, name='Foundry Heavyweight Tee', price='7.25', stock_quantity=2, description='Existing item')
        legacy_category = Category.objects.create(name='Tech')
        legacy = Product.objects.create(category=legacy_category, name='Keyboard', price='99.50', stock_quantity=3, description='Legacy')
        user = get_user_model().objects.create_user('legacycustomer')
        order = Order.objects.create(user=user, product=legacy, quantity=1)
        executor = MigrationExecutor(connection)
        executor.migrate([('product', '0005_initialize_streetwear_catalog')])
        historical_apps = executor.loader.project_state([('product', '0004_checkout_checkoutline')]).apps
        with connection.schema_editor() as editor:
            migration.initialize_catalog(historical_apps, editor)
        call_command('seed_demo', verbosity=0)
        existing.refresh_from_db()
        legacy.refresh_from_db()
        self.assertEqual((str(existing.price), existing.stock_quantity, existing.description), ('7.25', 2, 'Existing item'))
        self.assertEqual((str(legacy.price), legacy.stock_quantity), ('99.50', 3))
        self.assertTrue(Order.objects.filter(pk=order.pk, user=user, product=legacy).exists())
        self.assertEqual(Product.objects.filter(name='Foundry Heavyweight Tee', category__name='T-shirts').count(), 1)
        self.assertEqual(Product.objects.filter(name__in=[row[1] for row in migration.ITEMS]).count(), 24)
