from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, LoginView, OrderViewSet, ProductViewSet, RefreshView, ReviewViewSet, UserViewSet

router = DefaultRouter()
router.register('products', ProductViewSet, basename='product')
router.register('categories', CategoryViewSet, basename='category')
router.register('categorys', CategoryViewSet, basename='legacy-category')
router.register('users', UserViewSet, basename='user')
router.register('orders', OrderViewSet, basename='order')
router.register('reviews', ReviewViewSet, basename='review')
urlpatterns = router.urls + [path('token/', LoginView.as_view(), name='token_obtain_pair'),
                            path('token/refresh/', RefreshView.as_view(), name='token_refresh')]
