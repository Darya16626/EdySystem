from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

class UserAdmin(UserAdmin):
    def is_confirmed_display(self, obj):
        """Отображение статуса подтверждения"""
        return obj.is_confirmed
    is_confirmed_display.boolean = True
    is_confirmed_display.short_description = 'Подтвержден'

    def status_display(self, obj):
        """Отображение статуса"""
        return obj.get_status_display()
    status_display.short_description = 'Статус'

    def is_active_display(self, obj):
        """Отображение статуса активности"""
        return obj.is_active
    is_active_display.boolean = True
    is_active_display.short_description = 'Активен'

    list_display = [
        'email', 
        'first_name', 
        'last_name', 
        'patronymic', 
        'role', 
        'status_display',
        'is_confirmed_display',
        'phone', 
        'registration_date', 
        'is_active_display'
    ]
    list_filter = ['role', 'status', 'is_confirmed', 'registration_date']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-registration_date']
    readonly_fields = ('registration_date', 'last_login')

    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        ('Личные данные', {
            'fields': ('first_name', 'last_name', 'patronymic')
        }),
        ('Контакты', {
            'fields': ('phone', 'avatar')
        }),
        ('Права', {
            'fields': ('role', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        ('Статус', {
            'fields': ('status', 'is_confirmed')
        }),
        ('Даты', {
            'fields': ('last_login', 'registration_date'),
            'classes': ('collapse',)
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'first_name',
                'last_name',
                'patronymic',
                'phone',
                'role',
                'password1',
                'password2',
                'status',
                'is_confirmed',
                'is_staff',
                'is_superuser',
            ),
        }),
    )

admin.site.register(User, UserAdmin)
