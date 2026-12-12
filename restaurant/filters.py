import django_filters
from .models import Dish, Order


class DishFilter(django_filters.FilterSet):
  min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
  max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')

  class Meta:
    model = Dish
    fields = ['category', 'min_price', 'max_price']


class AdminOrderFilter(django_filters.FilterSet):
  date = django_filters.DateFilter(field_name='created_at', lookup_expr='date')

  class Meta:
    model = Order
    fields = ['status', 'date']