from django.urls import path
from . import views

urlpatterns = [
    path(
        'create/',
        views.create_product,
        name = 'create_product'
    ),
    path('active-products/', views.active_products, name = 'active_products'),
    path(
        'inactive-products/',
        views.inactive_products,
        name='inactive_products'
    ),
    path('<slug:slug>/', views.product_detail, name = 'product_detail'),
    path('edit/<slug:slug>/', views.edit_product, name = 'edit_product'),
]
