from django.contrib import admin
from .models import Category

# Register your models here.

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'parent',
        'is_active',
        'created_at',
        'count',
    )

    search_fields = (
        'name', 
        'slug',
    )

    list_filter = (
        'is_active',
        'created_at',
    )

    prepopulated_fields = {'slug': ('name',)}

    @admin.display(description = 'Products count')
    def count(self, obj):
        return obj.products.count()
