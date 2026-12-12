from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    AdminDishDetailView,
    AdminDishListCreateView,
    AdminOrderListView,
    AdminOrderStatusUpdateView,
    AdminStatsView,
    CardListCreateView,
    CardTopUpView,
    CategoryListView,
    DishDetailView,
    DishListView,
    OrderCancelView,
    OrderDetailView,
    OrderListCreateView,
    OrderPayView,
    RegisterView,
    UserProfileView,
    VerifyOTPView,
)

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/verify/', VerifyOTPView.as_view(), name='verify-otp'),
    path('auth/login/', TokenObtainPairView.as_view(), name='login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/me/', UserProfileView.as_view(), name='user-profile'),
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('dishes/', DishListView.as_view(), name='dish-list'),
    path('dishes/<int:pk>/', DishDetailView.as_view(), name='dish-detail'),
    path('orders/', OrderListCreateView.as_view(), name='order-list-create'),
    path('orders/<int:pk>/', OrderDetailView.as_view(), name='order-detail'),
    path(
        'orders/<int:pk>/cancel/',
        OrderCancelView.as_view(),
        name='order-cancel',
    ),
    path('orders/<int:pk>/pay/', OrderPayView.as_view(), name='order-pay'),
    path('cards/', CardListCreateView.as_view(), name='card-list-create'),
    path('cards/<int:pk>/topup/', CardTopUpView.as_view(), name='card-topup'),
    path(
        'admin/dishes/',
        AdminDishListCreateView.as_view(),
        name='admin-dish-list-create',
    ),
    path(
        'admin/dishes/<int:pk>/',
        AdminDishDetailView.as_view(),
        name='admin-dish-detail',
    ),
    path(
        'admin/orders/', AdminOrderListView.as_view(), name='admin-order-list'
    ),
    path(
        'admin/orders/<int:pk>/status/',
        AdminOrderStatusUpdateView.as_view(),
        name='admin-order-status',
    ),
    path('admin/stats/', AdminStatsView.as_view(), name='admin-stats'),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path(
        'docs/',
        SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui',
    ),
]