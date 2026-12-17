# auth_core/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import UserEntity, UserRoleEntity, PermissionEntity, SessionEntity, RoleType


class SessionInline(admin.TabularInline):
    model = SessionEntity
    extra = 0
    fields = ('token', 'device_info', 'expires_at')
    readonly_fields = ('token', 'device_info', 'expires_at')
    can_delete = True

    def has_add_permission(self, request, obj=None):
        return False  # Запрещаем добавлять сессии вручную


@admin.register(UserEntity)
class UserAdmin(BaseUserAdmin):
    # Поля, отображаемые в списке пользователей
    list_display = ('email', 'age', 'role', 'is_active', 'is_staff', 'is_superuser', 'date_joined')

    # Поля для поиска
    search_fields = ('email', 'id')

    # Фильтры в правой панели
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser', 'date_joined')

    # Поля, доступные для редактирования в форме создания/изменения
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Права доступа'), {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Важные даты'), {'fields': ('last_login', 'date_joined')}),
    )

    # Поля для формы создания пользователя (add_view)
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'role', 'password1', 'password2', 'is_active', 'is_staff'),
        }),
    )

    # Только для чтения поля
    readonly_fields = ('last_login', 'date_joined')

    # Порядок полей в форме
    ordering = ('-date_joined',)

    # Фильтры для множественного выбора
    filter_horizontal = ('groups', 'user_permissions')

    # Добавляем inline-сессии
    inlines = [SessionInline]

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj is None:  # Создание нового пользователя
            form.base_fields['role'].initial = RoleType.ATHLETE  # Роль по умолчанию
        return form


@admin.register(UserRoleEntity)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('id', 'type')
    search_fields = ('type',)
    list_filter = ('type',)

    def has_delete_permission(self, request, obj=None):
        # Запрещаем удалять роли, если они используются
        if obj and obj.userentity_set.exists():
            return False
        return super().has_delete_permission(request, obj)


@admin.register(PermissionEntity)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'description')
    search_fields = ('code', 'description')
    list_filter = ('code',)


@admin.register(SessionEntity)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'device_info', 'expires_at', 'is_expired')
    search_fields = ('token', 'user__email', 'device_info')
    list_filter = ('expires_at', 'user__role')
    readonly_fields = ('id', 'token', 'expires_at')

    def is_expired(self, obj):
        from django.utils import timezone
        return timezone.now() > obj.expires_at

    is_expired.boolean = True
    is_expired.short_description = 'Истёк'

    def has_add_permission(self, request):
        return False  # Сессии создаются автоматически, не вручную

    def has_change_permission(self, request, obj=None):
        return False  # Сессии только для просмотра