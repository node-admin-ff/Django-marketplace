from django.urls import path
from . import views

urlpatterns = [
    path('verify/', views.verify_otp_view, name='verify_otp'),
    path('login/', views.request_otp_view, name='request_otp'),
    path('', views.profile, name='profile'),
    path('logout/', views.logout_view, name='logout'),
    path('edit/', views.edit_profile, name='edit_profile'),
]

