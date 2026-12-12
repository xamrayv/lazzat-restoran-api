import random
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import serializers
from .models import Card, Category, Dish, Order, OrderItem, User


class RegisterSerializer(serializers.ModelSerializer):
  password = serializers.CharField(write_only=True)
  password_confirm = serializers.CharField(write_only=True)

  class Meta:
    model = User
    fields = ('email', 'username', 'password', 'password_confirm')

  def validate(self, data):
    if data['password'] != data['password_confirm']:
      raise serializers.ValidationError({'password': 'Parollar mos kelmadi.'})
    return data

  def create(self, validated_data):
    validated_data.pop('password_confirm')
    password = validated_data.pop('password')
    user = User.objects.create_user(
        **validated_data, password=password, is_active=False
    )

    otp = str(random.randint(100000, 999999))
    user.otp_code = otp
    user.otp_created_at = timezone.now()
    user.save()

    send_mail(
        subject='Lazzat Restoran - Tasdiqlash kodi',
        message=f'Sizning tasdiqlash kodingiz: {otp}',
        from_email='noreply@lazzat.uz',
        recipient_list=[user.email],
    )
    return user


class VerifyOTPSerializer(serializers.Serializer):
  email = serializers.EmailField()
  otp_code = serializers.CharField(max_length=6)


class UserProfileSerializer(serializers.ModelSerializer):

  class Meta:
    model = User
    fields = ('id', 'email', 'username', 'is_active', 'is_staff')
    read_only_fields = ('id', 'email', 'is_active', 'is_staff')


class CategorySerializer(serializers.ModelSerializer):

  class Meta:
    model = Category
    fields = '__all__'


class DishSerializer(serializers.ModelSerializer):

  class Meta:
    model = Dish
    fields = '__all__'


class OrderItemWriteSerializer(serializers.Serializer):
  dish = serializers.PrimaryKeyRelatedField(
      queryset=Dish.objects.filter(is_available=True)
  )
  quantity = serializers.IntegerField(min_value=1)


class OrderCreateSerializer(serializers.ModelSerializer):
  items = OrderItemWriteSerializer(many=True)

  class Meta:
    model = Order
    fields = ('id', 'items', 'total_price', 'status', 'is_paid', 'created_at')
    read_only_fields = ('id', 'total_price', 'status', 'is_paid', 'created_at')

  def validate_items(self, value):
    if not value:
      raise serializers.ValidationError("Kamida bitta taom tanlanishi kerak.")
    return value

  def create(self, validated_data):
    items_data = validated_data.pop('items')
    user = self.context['request'].user
    order = Order.objects.create(user=user, total_price=0)
    total = 0

    for item in items_data:
      dish = item['dish']
      quantity = item['quantity']
      total += dish.price * quantity
      OrderItem.objects.create(
          order=order, dish=dish, quantity=quantity, price=dish.price
      )

    order.total_price = total
    order.save()
    return order


class OrderItemReadSerializer(serializers.ModelSerializer):
  dish_name = serializers.CharField(source='dish.name', read_only=True)

  class Meta:
    model = OrderItem
    fields = ('id', 'dish', 'dish_name', 'quantity', 'price')


class OrderDetailSerializer(serializers.ModelSerializer):
  items = OrderItemReadSerializer(many=True, read_only=True)
  user_email = serializers.CharField(source='user.email', read_only=True)

  class Meta:
    model = Order
    fields = (
        'id',
        'user_email',
        'status',
        'is_paid',
        'total_price',
        'created_at',
        'items',
    )


class CardSerializer(serializers.ModelSerializer):
  number = serializers.CharField(write_only=True)
  masked_number = serializers.SerializerMethodField(read_only=True)

  class Meta:
    model = Card
    fields = ('id', 'number', 'masked_number', 'balance')

  def get_masked_number(self, obj):
    return f'XXXX XXXX XXXX {obj.number[-4:]}'

  def validate_number(self, value):
    if len(value) != 16 or not value.isdigit():
      raise serializers.ValidationError(
          "Karta raqami 16 ta raqamdan iborat bo'lishi kerak."
      )
    if Card.objects.filter(number=value).exists():
      raise serializers.ValidationError("Bu karta raqami allaqachon mavjud.")
    return value

  def create(self, validated_data):
    user = self.context['request'].user
    return Card.objects.create(user=user, **validated_data)


class CardTopUpSerializer(serializers.Serializer):
  amount = serializers.DecimalField(
      max_digits=12, decimal_places=2, min_value=1
  )


class OrderPaySerializer(serializers.Serializer):
  card_id = serializers.IntegerField()


class OrderStatusUpdateSerializer(serializers.Serializer):
  status = serializers.ChoiceField(choices=Order.STATUS_CHOICES)