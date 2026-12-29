from django.urls import path
from . import views

urlpatterns = [
    path('', views.shop, name='shop'),
    path('create/', views.create_shop, name='create_shop'),
    path('edit/', views.edit_shop, name='edit_shop'),
    path('<slug:slug>/', views.public_shop, name='public_shop')
]
