from django.contrib.auth import views as auth_views
from django.urls import path
from . import storefront as views
from .throttling import throttle_auth

urlpatterns = [
    path('', views.home, name='storefront'),
    path('shop/', views.shop, name='shop'),
    path('product/<int:pk>/', views.detail, name='product_detail'),
    path('collections/', views.collections, name='collections'),
    path('about/', views.about, name='about'),
    path('bag/', views.bag, name='bag'),
    path('bag/<int:pk>/', views.bag_update, name='bag_update'),
    path('checkout/', views.checkout, name='checkout'),
    path('account/', views.account, name='account'),
    path('account/orders/', views.orders, name='orders'),
    path('account/orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('account/legacy-orders/<int:pk>/', views.legacy_order_detail, name='legacy_order_detail'),
    path('account/login/', throttle_auth(scope='login', limit=10, window=60)(auth_views.LoginView.as_view(template_name='registration/login.html')), name='login'),
    path('account/logout/', auth_views.LogoutView.as_view(next_page='storefront'), name='logout'),
    path('account/register/', throttle_auth(scope='registration', limit=5, window=3600)(views.register), name='register'),
]
