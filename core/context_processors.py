from .roles import primary_role


def user_role(request):
    return {'user_role': primary_role(request.user) if request.user.is_authenticated else None}
