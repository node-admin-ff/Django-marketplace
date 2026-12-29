from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('orders/', include('orders.urls')),
    path('wallet/', include('balance.urls')),
    path('', include('core.urls')),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('products/', include('products.urls')),
    path('cart/', include('cart.urls')),
    path('category/', include('category.urls')),
    path('shop/', include('shops.urls')),
    path('reviews/', include('reviews.urls')),
]
