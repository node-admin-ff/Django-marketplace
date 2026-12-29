from django.contrib import admin
from .models import Product

# Register your models here.

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'shop', 'price', 'stock', 'is_active', 'created_at')
    search_fields = ('name', 'shop__name', 'slug')
    list_filter = ('is_active', 'created_at')
    actions = ['active', 'inactive']
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 25

    @admin.action(description='Tanlangan mahsulotlarni faollashtirish')
    def active(self, request, queryset):
        act = queryset.update(is_active=True)
        self.message_user(request, f'{act} ta mahsulot faollashtirildi')

    @admin.action(description='Tanlangan mahsulotlarni faolsizlantirish')
    def inactive(self, request, queryset):
        inact = queryset.update(is_active=False)
        self.message_user(request, f'{inact} ta mahsulot faolsizlantirildi')
