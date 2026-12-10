from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from .models import Category, Order, Product, Review

class StoreTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(username='customer', password='StrongTestPass123!')
        self.other = User.objects.create_user(username='other', password='StrongTestPass123!')
        self.admin = User.objects.create_user(username='staff', password='StrongTestPass123!', is_staff=True)
        self.category = Category.objects.create(name='Tech')
        self.product = Product.objects.create(name='Keyboard', category=self.category, price='20.00', stock_quantity=3, description='Compact')

    def login(self, user=None):
        self.client.force_authenticate(user=user or self.customer)

    def order(self, quantity, **extra):
        return self.client.post(reverse('order-list'), {'product': self.product.pk, 'quantity': quantity, **extra}, format='json')

    def test_public_catalog(self):
        response = self.client.get(reverse('product-list'), {'search': 'Keyboard', 'in_stock': 'true'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(self.client.get(reverse('product-list'), {'search': 'unknown'}).data['count'], 0)
        self.assertEqual(self.client.get(reverse('product-list'), {'in_stock': 'false'}).data['count'], 0)
        self.assertEqual(self.client.get(reverse('category-list')).status_code, 200)

    def test_staff_catalog_writes(self):
        payload = {'name': 'New', 'category': self.category.pk, 'price': '10.00', 'stock_quantity': 4, 'description': 'Test'}
        self.assertEqual(self.client.post(reverse('product-list'), payload).status_code, 401)
        self.login()
        self.assertEqual(self.client.post(reverse('product-list'), payload).status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.post(reverse('product-list'), payload).status_code, 201)

    def test_registration_and_jwt(self):
        response = self.client.post(reverse('user-list'), {'username': 'newperson', 'email': 'new@example.com', 'password': 'N3wTestPass!3472'})
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        user = get_user_model().objects.get(username='newperson')
        self.assertTrue(user.check_password('N3wTestPass!3472'))
        response = self.client.post(reverse('token_obtain_pair'), {'username': 'newperson', 'password': 'N3wTestPass!3472'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertEqual(self.client.post(reverse('token_refresh'), {'refresh': response.data['refresh']}).status_code, 200)

    def test_order_stock_and_owner(self):
        self.login()
        response = self.order(2, user=self.other.pk)
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 1)
        order = Order.objects.get()
        self.assertEqual(order.user, self.customer)
        self.assertEqual(self.client.patch(reverse('order-detail', args=[order.pk]), {'quantity': 1}).status_code, 405)
        self.login(self.other)
        self.assertEqual(self.client.get(reverse('order-detail', args=[order.pk])).status_code, 404)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse('order-detail', args=[order.pk])).status_code, 200)

    def test_insufficient_stock_and_zero_quantity(self):
        self.login()
        for quantity in (0, 4):
            self.assertEqual(self.order(quantity).status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertFalse(Order.objects.exists())

    def test_order_requires_authentication(self):
        self.assertEqual(self.order(1).status_code, 401)

    def test_review_ownership(self):
        self.login()
        response = self.client.post(reverse('review-list'), {'product': self.product.pk, 'rating': 5, 'comment': 'Great', 'user': self.other.pk})
        self.assertEqual(response.status_code, 201)
        review = Review.objects.get()
        self.assertEqual(review.user, self.customer)
        self.login(self.other)
        url = reverse('review-detail', args=[review.pk])
        self.assertEqual(self.client.patch(url, {'comment': 'Changed'}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.login()
        self.assertEqual(self.client.patch(url, {'comment': 'Updated'}).status_code, 200)

    def test_account_isolation(self):
        self.login()
        self.assertEqual(self.client.get(reverse('user-detail', args=[self.other.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('user-detail', args=[self.customer.pk])).status_code, 200)

    def test_storefront(self):
        self.assertEqual(self.client.get('/').status_code, 200)

    def test_health_endpoint(self):
        self.assertEqual(self.client.get(reverse('health')).status_code, 200)
        self.assertEqual(self.client.get(reverse('health')).json(), {'status': 'ok'})
        self.assertEqual(self.client.post(reverse('health')).status_code, 405)

    def test_health_database_unavailable(self):
        from unittest.mock import patch
        from django.db.utils import OperationalError
        with patch('config.health.connection.cursor', side_effect=OperationalError('offline')):
            response = self.client.get(reverse('health'))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})
