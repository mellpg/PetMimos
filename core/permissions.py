from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrAdmin(BasePermission):
    """
    Permite acesso apenas ao dono do recurso (obj.user) ou a administradores (is_staff).
    Retorna 403 Forbidden para terceiros autenticados e 401 para anônimos.
    """

    message = "Você não tem permissão para acessar ou alterar este recurso."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        owner = getattr(obj, "user", None)
        return owner is not None and owner.pk == request.user.pk


class IsAdminOrReadOnly(BasePermission):
    """
    Leitura pública (GET/HEAD/OPTIONS); criação, edição e exclusão apenas para admins (is_staff).
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_staff
        )
