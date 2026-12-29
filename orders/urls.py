from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path('my-orders/', views.BuyerOrderView.as_view(), name='buyer_order'),
    path('my-orders/detail/<int:pk>/', views.ShopOrderDetailView.as_view(), name='shop_order_detail'),
    path('seller/orders/', views.SellerOrderView.as_view(), name='seller_order')

]

