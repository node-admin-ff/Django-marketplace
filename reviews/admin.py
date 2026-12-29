from django.contrib import admin
from .models import Review

# Register your models here.

@admin.register(Review)
class CustomReviewAdmin(admin.ModelAdmin):
    list_display = [
        'username',
        'product_name',
        'rating',
        'comment',
        'created_at',
    ]

    search_fields = [
        'user__username',
        'product__name',
    ]

    list_filter = [
        'rating',
        'created_at',
    ]

    ordering = [
        '-created_at',
    ]

    readonly_fields = [
        'created_at',
    ]

    @admin.display(description = 'Username')
    def username(self, obj):
        if obj.user:
            return obj.user.username
        else:
            return 'Deleted user'

    @admin.display(description = 'Product')
    def product_name(self, obj):
        return obj.product.name
