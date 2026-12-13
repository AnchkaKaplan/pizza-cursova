import json
from functools import wraps

from django.http import JsonResponse


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def json_object(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def permission_required(permission):
    def decorator(view):
        @wraps(view)
        def guarded(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return error("Войдите в аккаунт", 401)
            if not request.user.has_perm(permission):
                return error("Нет доступа", 403)
            return view(request, *args, **kwargs)
        return guarded
    return decorator
