from django.db import models
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q, F

from shops.models import Shop
from products.models import Product
from balance.models import Transaction, Balance

User = get_user_model()


class MainOrder(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='main_orders')
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    first_name = models.CharField(max_length=20)
    last_name = models.CharField(max_length=20)
    phone = models.CharField(max_length=13)
    address = models.CharField(max_length=50)


class ShopOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SHIPPED = 'shipped', 'Shipped'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'

    main_order = models.ForeignKey(MainOrder, on_delete=models.CASCADE, related_name='shop_orders')
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    shipped_at = models.DateTimeField(null=True, blank=True)
    
    @classmethod
    def accept_order(cls, shop_order_ids, user):
        try:
            with transaction.atomic():
                orders = list(cls.objects.select_for_update().filter(
                    id__in=shop_order_ids,
                    main_order__user=user,
                    status=cls.Status.SHIPPED,
                ).select_related('shop'))
                if not orders:
                    return False
                for order in orders:
                    order.status = cls.Status.DELIVERED
                    order.save(update_fields=['status'])
                    tr = Transaction.objects.create(
                        user=order.shop.owner,
                        amount=order.total_price,
                        type=Transaction.Type.SELL,
                        order=order.main_order,
                    )
                    if not tr.apply_to_balance():
                        raise ValueError('Balans xatosi')
                return True
        except Exception:
            return False
            
    @classmethod
    def cancel_order(cls, shop_order_ids, user):
        limit = timezone.now() - timedelta(days=3)
        try:
            with transaction.atomic():
                orders = list(cls.objects.select_for_update().filter(
                    id__in=shop_order_ids,
                    main_order__user=user,
                ).filter(
                    Q(status=cls.Status.SHIPPED) | 
                    Q(status=cls.Status.PENDING, main_order__created_at__lte=limit)
                ).prefetch_related('items'))
                if not orders:
                    return False
                for order in orders:
                    order.status = cls.Status.CANCELLED
                    order.save(update_fields=['status'])
                    for item in order.items.all():
                        if item.product_id:
                            Product.objects.filter(id=item.product_id).update(
                                stock=F('stock') + item.quantity)
                    tr = Transaction.objects.create(
                        user=user,
                        amount=order.total_price,
                        type=Transaction.Type.REFUND, 
                        order=order.main_order,)
                    if not tr.apply_to_balance():
                        raise ValueError('Balans xatosi')
                return True
        except Exception:
            return False

    @classmethod
    def confirm_order(cls, user, order_ids):
        try:
            with transaction.atomic():
                orders = cls.objects.select_for_update().filter(
                    shop__owner=user,
                    id__in=order_ids,
                    status=cls.Status.PENDING)
                updated_count = orders.update(status=cls.Status.SHIPPED, shipped_at=timezone.now())
                if not updated_count:
                    return False, 0
                return True, updated_count
        except Exception:
            return False, 0

    @classmethod
    def reject_order(cls, user, order_ids):
        limit = timezone.now() - timedelta(days=3)
        try:
            with transaction.atomic():
                orders = list(cls.objects.select_for_update().filter(
                    Q(status=cls.Status.PENDING) | Q(status=cls.Status.SHIPPED, shipped_at__lt=limit),
                    shop__owner=user,
                    id__in=order_ids,).prefetch_related('items').select_related('main_order__user'))
                if not orders:
                    return False, 0
                ids = [o.id for o in orders]
                cls.objects.filter(id__in=ids).update(status=cls.Status.CANCELLED)
                product_ids = {
                    item.product_id
                    for order in orders
                    for item in order.items.all()
                    if item.product_id
                }
                if product_ids:
                    list(Product.objects.select_for_update().filter(id__in=product_ids).order_by('id'))
                for order in orders:
                    for item in order.items.all():
                        if item.product_id:
                            Product.objects.filter(id=item.product_id).update(stock=F('stock') + item.quantity)
                    tr = Transaction.objects.create(
                        user=order.main_order.user,
                        amount=order.total_price,
                        type=Transaction.Type.REFUND,
                        order=order.main_order)
                    if not tr.apply_to_balance():
                        raise ValueError('Balans xatosi.')
                return True, len(orders)
        except Exception:
            return False, 0


class OrderItem(models.Model):
    shop_order = models.ForeignKey(ShopOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()

    def subtotal(self):
        return self.price * self.quantity

