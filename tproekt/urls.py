from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.http import FileResponse, Http404
from django.views.static import serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('chaining/', include('smart_selects.urls')),
    path('', include('glawnoe.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)


# ---------------------------------------------------------------------------
# Панель React (собранная frontend/dist) с этого же сервера: http://<компьютер>:8000/
# На сервере дилера так панель работает без интернета и без отдельного Node.js.
# ---------------------------------------------------------------------------
FRONTEND_DIST = settings.BASE_DIR / 'frontend' / 'dist'


def react_app(request, path=''):
    candidate = (FRONTEND_DIST / path).resolve()
    if path and candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
        return FileResponse(open(candidate, 'rb'))
    index = FRONTEND_DIST / 'index.html'
    if not index.exists():
        raise Http404('Панель не собрана: выполните npm run build в папке frontend')
    return FileResponse(open(index, 'rb'), content_type='text/html; charset=utf-8')


urlpatterns += [
    re_path(r'^assets/(?P<path>.*)$', serve, {'document_root': FRONTEND_DIST / 'assets'}),
    # Фото товаров — и в DEBUG, и на хостинге (media/ не в STATICFILES_DIRS)
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^(?!api/|admin/|static/|media/|chaining/)(?P<path>.*)$', react_app),
]
