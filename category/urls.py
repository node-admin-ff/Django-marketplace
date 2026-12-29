from django.urls import path
from . import views

urlpatterns = [
    path('', views.categories, name='categories'),
    path('all/<slug:slug>/', views.all_products, name='all_products'),
    path('<slug:slug>/', views.subcategory_detail, name='subcategory_detail'),
]
