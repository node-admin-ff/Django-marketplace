from django.urls import path
from .views import ShopReviewsView, UserReviewsView

urlpatterns = [
    path('', UserReviewsView.as_view(), name='user_reviews'),
    path('shop/', ShopReviewsView.as_view(), name='shop_reviews'),
]

