from django.urls import path
from . import views

urlpatterns = [
    path('', views.cart_detail, name = 'cart_detail'),
    path('add/<slug:slug>/', views.add_cart, name = 'add_cart'),
    path('remove/<slug:slug>/', views.cart_remove, name = 'cart_remove'),
    path('reduce/<slug:slug>/', views.cart_reducing, name = 'cart_reducing'),
    path('increase/<slug:slug>/', views.cart_increasing, name = 'cart_increasing'),
    path('delete-selected/', views.delete_selected_items, name='delete_selected_items'),
]
