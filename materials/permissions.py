from rest_framework import permissions

MODERATOR_GROUP = "moderators"


def is_moderator(user):
    return user.is_authenticated and user.groups.filter(name=MODERATOR_GROUP).exists()


class IsModerator(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_moderator(request.user)

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


class IsOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user
