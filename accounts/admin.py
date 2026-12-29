from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

# Register your models here.

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = UserAdmin.list_display + ("role", "is_email_verified")

    fieldsets = UserAdmin.fieldsets + (
        ('Marketplace', {'fields': ('role',)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Marketplace', {'fields': ('role',)}),
    )
