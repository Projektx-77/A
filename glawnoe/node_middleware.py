"""
Middleware сервера дилера (NODE_ROLE=local).

• Успешные изменения из панели React (POST/PUT/PATCH/DELETE /api/...) записываются
  в журнал, чтобы потом повторить их на центральном сервере.
• Пока база заменяется свежими данными центрального, запись ждёт (write_lock).
• Изменения через Django admin на сервере дилера запрещены: их нельзя было бы
  перенести на центральный сервер.
На центральном сервере middleware ничего не делает.
"""
import json

from django.conf import settings
from django.http import JsonResponse

from . import node_sync

SAFE_METHODS = ('GET', 'HEAD', 'OPTIONS')
NOT_JOURNALED = ('/api/token', '/api/sync/', '/api/node/', '/api/health', '/api/login/')


def _jwt_user(request):
    try:
        from rest_framework_simplejwt.authentication import JWTAuthentication
        res = JWTAuthentication().authenticate(request)
        return res[0] if res else None
    except Exception:
        return None


def _body(request):
    if request.content_type == 'application/json':
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except ValueError:
            return {}
    return {k: v for k, v in request.POST.items()}  # файлы (фото товара) не переносятся


class NodeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if settings.NODE_ROLE != 'local':
            return self.get_response(request)

        node_sync.ensure_started()

        if request.method in SAFE_METHODS:
            return self.get_response(request)

        path = request.path
        if path.startswith('/api/node/'):
            return self.get_response(request)  # управление синхронизацией — без блокировки записи
        if path.startswith('/admin/') and not path.startswith(('/admin/login', '/admin/logout')):
            return JsonResponse(
                {'detail': 'На сервере дилера изменения делаются через панель. '
                           'Django admin — только на центральном сервере.'},
                status=403,
            )

        with node_sync.write_lock:
            journal = path.startswith('/api/') and not path.startswith(NOT_JOURNALED)
            if not journal:
                return self.get_response(request)

            body = _body(request)
            user = _jwt_user(request)
            response = self.get_response(request)
            if 200 <= response.status_code < 300:
                node_sync.record_api(request, user, body, response)
            return response
