from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .filters import ProductFilter
from .models import Category, Order, Product, Review
from .permissions import ReviewOwnerOrStaff, StaffOrReadOnly
from .serializers import CategorySerializer, OrderSerializer, ProductSerializer, ReviewSerializer, UserSerializer

User = get_user_model()

class ProtectedDeleteMixin:
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError({'detail': 'Cannot delete a record referenced by existing data.'}) from exc

class UserViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        return [AllowAny()] if self.action == 'create' else super().get_permissions()

    def get_throttles(self):
        if self.action == 'create':
            self.throttle_scope = 'auth'
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return User.objects.none()
        qs = User.objects.order_by('id')
        return qs if self.request.user.is_staff else qs.filter(pk=self.request.user.pk)

class ProductViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [StaffOrReadOnly]
    serializer_class = ProductSerializer
    queryset = Product.objects.select_related('category').order_by('name', 'id')
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ['name', 'description', 'category__name']
    ordering_fields = ['price', 'name', 'created_date']

class CategoryViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [StaffOrReadOnly]
    serializer_class = CategorySerializer
    queryset = Category.objects.order_by('name', 'id')

class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Order.objects.select_related('user', 'product').order_by('-id')
        if not self.request.user.is_authenticated:
            return qs.none()
        return qs if self.request.user.is_staff else qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [ReviewOwnerOrStaff]
    queryset = Review.objects.select_related('user', 'product').order_by('-id')
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['product']

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class LoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

class RefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'
