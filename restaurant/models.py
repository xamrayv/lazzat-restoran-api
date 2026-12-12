from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):

  def create_user(self, email, username, password=None, **extra_fields):
    if not email:
      raise ValueError("Email kiritilishi shart")
    email = self.normalize_email(email)
    user = self.model(email=email, username=username, **extra_fields)
    user.set_password(password)
    user.save(using=self._db)
    return user

  def create_superuser(self, email, username, password=None, **extra_fields):
    extra_fields.setdefault("is_staff", True)
    extra_fields.setdefault("is_superuser", True)
    extra_fields.setdefault("is_active", True)
    return self.create_user(email, username, password, **extra_fields)


class User(AbstractUser):
  email = models.EmailField(unique=True)
  otp_code = models.CharField(max_length=6, blank=True, null=True)
  otp_created_at = models.DateTimeField(blank=True, null=True)

  objects = UserManager()
  USERNAME_FIELD = "email"
  REQUIRED_FIELDS = ["username"]


class Category(models.Model):
  name = models.CharField(max_length=255)

  def __str__(self):
    return self.name


class Dish(models.Model):
  name = models.CharField(max_length=255)
  description = models.TextField()
  price = models.DecimalField(max_digits=10, decimal_places=2)
  category = models.ForeignKey(
      Category, related_name="dishes", on_delete=models.CASCADE
  )
  is_available = models.BooleanField(default=True)

  def __str__(self):
    return self.name


class Order(models.Model):
  STATUS_CHOICES = (
      ("yangi", "Yangi"),
      ("tayyorlanmoqda", "Tayyorlanmoqda"),
      ("tayyor", "Tayyor"),
      ("yetkazildi", "Yetkazildi"),
      ("bekor", "Bekor qilingan"),
  )
  user = models.ForeignKey(
      User, related_name="orders", on_delete=models.CASCADE
  )
  status = models.CharField(
      max_length=30, choices=STATUS_CHOICES, default="yangi"
  )
  is_paid = models.BooleanField(default=False)
  total_price = models.DecimalField(
      max_digits=10, decimal_places=2, default=0.00
  )
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return f"Buyurtma #{self.id} - {self.user.email}"


class OrderItem(models.Model):
  order = models.ForeignKey(
      Order, related_name="items", on_delete=models.CASCADE
  )
  dish = models.ForeignKey(Dish, on_delete=models.CASCADE)
  quantity = models.PositiveIntegerField(default=1)
  price = models.DecimalField(max_digits=10, decimal_places=2)


class Card(models.Model):
  user = models.ForeignKey(User, related_name="cards", on_delete=models.CASCADE)
  number = models.CharField(max_length=16, unique=True)
  balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

  def __str__(self):
    return f"XXXX XXXX XXXX {self.number[-4:]} ({self.user.email})"