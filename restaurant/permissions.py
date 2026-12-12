from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):

  def has_object_permission(self, request, view, obj):
    return obj.user == request.user


class IsRestaurantAdmin(BasePermission):

  def has_permission(self, request, view):
    return bool(
        request.user
        and request.user.is_authenticated
        and request.user.is_staff
    )