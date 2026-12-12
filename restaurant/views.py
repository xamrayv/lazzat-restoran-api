from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import AdminOrderFilter, DishFilter
from .models import Card, Category, Dish, Order, OrderItem, User
from .pagination import StandardPagination
from .permissions import IsOwner, IsRestaurantAdmin
from .serializers import (
    CardSerializer,
    CardTopUpSerializer,
    CategorySerializer,
    DishSerializer,
    OrderCreateSerializer,
    OrderDetailSerializer,
    OrderPaySerializer,
    OrderStatusUpdateSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    VerifyOTPSerializer,
)


# 1. AUTH & PROFILE
class RegisterView(generics.CreateAPIView):
  queryset = User.objects.all()
  serializer_class = RegisterSerializer
  permission_classes = [AllowAny]


class VerifyOTPView(generics.GenericAPIView):
  serializer_class = VerifyOTPSerializer
  permission_classes = [AllowAny]

  def post(self, request):
    serializer = self.get_serializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"]
    code = serializer.validated_data["otp_code"]

    try:
      user = User.objects.get(email=email)
    except User.DoesNotExist:
      return Response(
          {"error": "Foydalanuvchi topilmadi."},
          status=status.HTTP_404_NOT_FOUND,
      )

    if user.otp_code != code:
      return Response(
          {"error": "OTP kod noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST
      )

    if (
        user.otp_created_at
        and (timezone.now() - user.otp_created_at).total_seconds() > 300
    ):
      return Response(
          {"error": "OTP kod muddati (5 daqiqa) tugagan."},
          status=status.HTTP_400_BAD_REQUEST,
      )

    user.is_active = True
    user.otp_code = None
    user.save()
    return Response(
        {"message": "Hisob muvaffaqiyatli faollashtirildi."},
        status=status.HTTP_200_OK,
    )


class UserProfileView(generics.RetrieveUpdateAPIView):
  serializer_class = UserProfileSerializer
  permission_classes = [IsAuthenticated]

  def get_object(self):
    return self.request.user


# 2. MENU
class CategoryListView(generics.ListAPIView):
  queryset = Category.objects.all()
  serializer_class = CategorySerializer
  permission_classes = [AllowAny]


class DishListView(generics.ListAPIView):
  queryset = Dish.objects.filter(is_available=True)
  serializer_class = DishSerializer
  permission_classes = [AllowAny]
  pagination_class = StandardPagination
  filterset_class = DishFilter
  search_fields = ["name", "description"]
  ordering_fields = ["price", "name"]


class DishDetailView(generics.RetrieveAPIView):
  queryset = Dish.objects.filter(is_available=True)
  serializer_class = DishSerializer
  permission_classes = [AllowAny]


# 3. ORDERS
class OrderListCreateView(generics.ListCreateAPIView):
  permission_classes = [IsAuthenticated]
  pagination_class = StandardPagination
  filterset_fields = ["status"]

  def get_serializer_class(self):
    if self.request.method == "POST":
      return OrderCreateSerializer
    return OrderDetailSerializer

  def get_queryset(self):
    return Order.objects.filter(user=self.request.user).order_by("-created_at")


class OrderDetailView(generics.RetrieveAPIView):
  queryset = Order.objects.all()
  serializer_class = OrderDetailSerializer
  permission_classes = [IsAuthenticated, IsOwner]


class OrderCancelView(APIView):
  permission_classes = [IsAuthenticated, IsOwner]

  def post(self, request, pk):
    try:
      order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
      return Response(
          {"error": "Buyurtma topilmadi."}, status=status.HTTP_404_NOT_FOUND
      )

    self.check_object_permissions(request, order)

    if order.status != "yangi" or order.is_paid:
      return Response(
          {
              "error": (
                  "Faqat holati 'yangi' va to'lanmagan buyurtmani bekor qilish"
                  " mumkin."
              )
          },
          status=status.HTTP_400_BAD_REQUEST,
      )

    order.status = "bekor"
    order.save()
    return Response(
        {"message": "Buyurtma bekor qilindi."}, status=status.HTTP_200_OK
    )


# 4. CARDS & PAYMENT
class CardListCreateView(generics.ListCreateAPIView):
  serializer_class = CardSerializer
  permission_classes = [IsAuthenticated]

  def get_queryset(self):
    return Card.objects.filter(user=self.request.user)


class CardTopUpView(generics.GenericAPIView):
  serializer_class = CardTopUpSerializer
  permission_classes = [IsAuthenticated, IsOwner]

  def post(self, request, pk):
    try:
      card = Card.objects.get(pk=pk)
    except Card.DoesNotExist:
      return Response(
          {"error": "Karta topilmadi."}, status=status.HTTP_404_NOT_FOUND
      )

    self.check_object_permissions(request, card)
    serializer = self.get_serializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    amount = Decimal(serializer.validated_data["amount"])
    card.balance += amount
    card.save()
    return Response(
        {"message": "Balans to'ldirildi.", "balance": card.balance},
        status=status.HTTP_200_OK,
    )


class OrderPayView(generics.GenericAPIView):
  serializer_class = OrderPaySerializer
  permission_classes = [IsAuthenticated]

  def post(self, request, pk):
    serializer = self.get_serializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    card_id = serializer.validated_data["card_id"]

    try:
      order = Order.objects.get(pk=pk, user=request.user)
    except Order.DoesNotExist:
      return Response(
          {"error": "Buyurtma topilmadi."}, status=status.HTTP_404_NOT_FOUND
      )

    try:
      card = Card.objects.get(pk=card_id, user=request.user)
    except Card.DoesNotExist:
      return Response(
          {"error": "Karta topilmadi yoki sizga tegishli emas."},
          status=status.HTTP_404_NOT_FOUND,
      )

    if order.is_paid:
      return Response(
          {"error": "Bu buyurtma allaqachon to'langan."},
          status=status.HTTP_400_BAD_REQUEST,
      )

    if order.status == "bekor":
      return Response(
          {"error": "Bekor qilingan buyurtmani to'lab bo'lmaydi."},
          status=status.HTTP_400_BAD_REQUEST,
      )

    if card.balance < order.total_price:
      return Response(
          {"error": "Mablag' yetarli emas"}, status=status.HTTP_400_BAD_REQUEST
      )

    with transaction.atomic():
      card.balance -= order.total_price
      card.save()
      order.is_paid = True
      order.status = "tayyorlanmoqda"
      order.save()

    return Response(
        {"message": "To'lov muvaffaqiyatli amalga oshirildi."},
        status=status.HTTP_200_OK,
    )


# 5. ADMIN PANEL API
class AdminDishListCreateView(generics.ListCreateAPIView):
  queryset = Dish.objects.all()
  serializer_class = DishSerializer
  permission_classes = [IsRestaurantAdmin]


class AdminDishDetailView(generics.RetrieveUpdateDestroyAPIView):
  queryset = Dish.objects.all()
  serializer_class = DishSerializer
  permission_classes = [IsRestaurantAdmin]


class AdminOrderListView(generics.ListAPIView):
  queryset = Order.objects.all().order_by("-created_at")
  serializer_class = OrderDetailSerializer
  permission_classes = [IsRestaurantAdmin]
  filterset_class = AdminOrderFilter
  search_fields = ["user__email"]


class AdminOrderStatusUpdateView(generics.GenericAPIView):
  serializer_class = OrderStatusUpdateSerializer
  permission_classes = [IsRestaurantAdmin]

  def patch(self, request, pk):
    try:
      order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
      return Response(
          {"error": "Buyurtma topilmadi."}, status=status.HTTP_404_NOT_FOUND
      )

    if order.status in ["bekor", "yetkazildi"]:
      return Response(
          {
              "error": (
                  "Bekor qilingan yoki yetkazilgan buyurtma holatini o'zgartirib"
                  " bo'lmaydi."
              )
          },
          status=status.HTTP_400_BAD_REQUEST,
      )

    serializer = self.get_serializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    order.status = serializer.validated_data["status"]
    order.save()
    return Response(
        {"message": "Buyurtma holati yangilandi.", "status": order.status},
        status=status.HTTP_200_OK,
    )


# BONUS: STATISTIKA
class AdminStatsView(APIView):
  permission_classes = [IsRestaurantAdmin]

  def get(self, request):
    total_orders = Order.objects.count()
    paid_orders = Order.objects.filter(is_paid=True)
    paid_orders_count = paid_orders.count()
    total_revenue = (
        paid_orders.aggregate(total=Sum("total_price"))["total"] or 0
    )

    top_dishes = (
        OrderItem.objects.filter(order__is_paid=True)
        .values("dish__id", "dish__name")
        .annotate(total_ordered=Sum("quantity"))
        .order_by("-total_ordered")[:3]
    )

    return Response(
        {
            "total_orders": total_orders,
            "paid_orders_count": paid_orders_count,
            "total_revenue": total_revenue,
            "top_3_dishes": list(top_dishes),
        },
        status=status.HTTP_200_OK,
    )