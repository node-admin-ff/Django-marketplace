from django.urls import path
from . import views

urlpatterns = [
    path('', views.wallet,  name = 'wallet'),
    path('depozit/', views.depozit, name = 'depozit'),
    path('withdrawal/', views.withdrawal, name = 'withdrawal'),
    path('verify-withdrawal/', views.verify_withdrawal, name = 'verify_withdrawal'),

]
