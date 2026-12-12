from django.contrib import admin
from .models import Card, Category, Dish, Order, OrderItem, User

admin.site.register(User)
admin.site.register(Category)
admin.site.register(Dish)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Card)