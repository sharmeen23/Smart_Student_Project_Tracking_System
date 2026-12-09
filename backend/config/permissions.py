from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    """Base permission checking authenticated user's role against allowed_roles."""

    allowed_roles = ()

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role in self.allowed_roles
        )


class IsAdmin(RolePermission):
    allowed_roles = ('ADMIN',)


class IsCoordinator(RolePermission):
    allowed_roles = ('COORDINATOR',)


class IsMentor(RolePermission):
    allowed_roles = ('MENTOR',)


class IsStudent(RolePermission):
    allowed_roles = ('STUDENT',)


class IsAdminOrCoordinator(RolePermission):
    allowed_roles = ('ADMIN', 'COORDINATOR')


class IsCoordinatorOrMentor(RolePermission):
    allowed_roles = ('COORDINATOR', 'MENTOR')
