from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import AuditLog, NodeJournal, NodeIdMap, NodeState, SyncReceipt, DataVersion
import json

# Служебные модели синхронизации: не логируются и не меняют версию данных
_SYNC_MODELS = (AuditLog, NodeJournal, NodeIdMap, NodeState, SyncReceipt, DataVersion)


def _bump_version(sender, **kwargs):
    """Любое изменение данных — сервер дилера узнает, что пора обновиться."""
    if kwargs.get('raw') or sender in _SYNC_MODELS:
        return
    if sender._meta.app_label not in ('glawnoe', 'auth'):
        return
    update_fields = kwargs.get('update_fields')
    if update_fields and set(update_fields) <= {'last_login'}:
        return  # вход пользователя — данные не менялись
    try:
        DataVersion.bump()
    except Exception:
        pass


post_save.connect(_bump_version, dispatch_uid='glawnoe_bump_version_save')
post_delete.connect(_bump_version, dispatch_uid='glawnoe_bump_version_delete')


def get_client_ip(request):
    """Получение IP адреса из запроса"""
    if hasattr(request, 'META'):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    return None


def get_current_user():
    """Получение текущего пользователя из thread local storage"""
    try:
        from django.contrib.auth import get_user
        from django.utils.functional import SimpleLazyObject
        # Для работы с celery и другими фоновыми задачами
        import threading
        local_data = getattr(threading.current_thread(), 'request', None)
        if local_data and hasattr(local_data, 'user'):
            user = local_data.user
            if isinstance(user, SimpleLazyObject):
                user = user._wrapped if hasattr(user, '_wrapped') else user
            return user if user.is_authenticated else None
    except:
        pass
    return None


def get_user_role(user):
    """Получение роли пользователя"""
    if user and hasattr(user, 'security'):
        return user.security.role
    return None


@receiver(pre_save)
def log_model_changes(sender, **kwargs):
    """Логирование изменений перед сохранением"""
    instance = kwargs.get('instance')
    
    # Пропускаем служебные модели и загрузку снимка данных (raw)
    if sender in _SYNC_MODELS or kwargs.get('raw'):
        return
    
    # Пропускаем миграции и системные модели
    if not hasattr(instance, '_state') or instance._state.adding:
        return
    
    try:
        # Получаем старые значения из базы
        if instance.pk:
            old_instance = sender.objects.get(pk=instance.pk)
            changed_fields = {}
            
            # Сравниваем все поля
            for field in sender._meta.get_fields():
                if hasattr(field, 'name') and hasattr(old_instance, field.name) and hasattr(instance, field.name):
                    old_value = getattr(old_instance, field.name)
                    new_value = getattr(instance, field.name)
                    
                    # Пропускаем авто-поля и внешние ключи к User
                    if field.name in ['id', 'created_at', 'updated_at']:
                        continue
                    
                    # Сравниваем значения
                    if old_value != new_value:
                        changed_fields[field.name] = {
                            'old': str(old_value) if old_value is not None else None,
                            'new': str(new_value) if new_value is not None else None
                        }
            
            # Сохраняем измененные поля в экземпляре для использования в post_save
            if changed_fields:
                instance._changed_fields = changed_fields
    except sender.DoesNotExist:
        pass
    except Exception as e:
        pass


@receiver(post_save)
def log_create_update(sender, **kwargs):
    """Логирование создания и обновления объектов"""
    instance = kwargs.get('instance')
    created = kwargs.get('created')
    
    # Пропускаем служебные модели и загрузку снимка данных (raw)
    if sender in _SYNC_MODELS or kwargs.get('raw'):
        return
    
    # Пропускаем системные модели без названия
    if not hasattr(instance, '__class__'):
        return
    
    model_name = instance.__class__.__name__
    
    # Пропускаем некоторые системные модели
    skipped_models = ['ContentType', 'Session', 'LogEntry', 'Permission']
    if model_name in skipped_models:
        return
    
    try:
        # Получаем текущего пользователя
        user = get_current_user()
        if not user:
            return
        
        # Получаем роль пользователя
        user_role = get_user_role(user)
        
        # Определяем действие
        action = 'create' if created else 'update'
        
        # Получаем измененные поля
        changed_fields = getattr(instance, '_changed_fields', {})
        if not created and not changed_fields:
            # Если не было изменений, пропускаем
            return
        
        # Создаем запись в логе
        AuditLog.objects.create(
            user=user,
            user_role=user_role,
            model_name=model_name,
            object_id=instance.pk,
            object_repr=str(instance)[:255],
            action=action,
            changed_fields=changed_fields,
            description=f"{'Создание' if created else 'Изменение'} записи {model_name}"
        )
        
        # Очищаем временные данные
        if hasattr(instance, '_changed_fields'):
            delattr(instance, '_changed_fields')
            
    except Exception as e:
        pass


@receiver(post_delete)
def log_delete(sender, **kwargs):
    """Логирование удаления объектов"""
    instance = kwargs.get('instance')
    
    # Пропускаем служебные модели
    if sender in _SYNC_MODELS:
        return
    
    # Пропускаем системные модели
    if not hasattr(instance, '__class__'):
        return
    
    model_name = instance.__class__.__name__
    
    # Пропускаем некоторые системные модели
    skipped_models = ['ContentType', 'Session', 'LogEntry', 'Permission']
    if model_name in skipped_models:
        return
    
    try:
        # Получаем текущего пользователя
        user = get_current_user()
        if not user:
            return
        
        # Получаем роль пользователя
        user_role = get_user_role(user)
        
        # Создаем запись в логе
        AuditLog.objects.create(
            user=user,
            user_role=user_role,
            model_name=model_name,
            object_id=instance.pk if hasattr(instance, 'pk') else None,
            object_repr=str(instance)[:255],
            action='delete',
            changed_fields={'deleted': 'object was deleted'},
            description=f"Удаление записи {model_name}"
        )
    except Exception as e:
        pass


# Middleware для сохранения request в thread local storage
class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        import threading
        # Сохраняем request в thread local storage
        threading.current_thread().request = request
        response = self.get_response(request)
        # Очищаем после обработки
        if hasattr(threading.current_thread(), 'request'):
            delattr(threading.current_thread(), 'request')
        return response