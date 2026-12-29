from django.db import models
from accounts.models import User
from products.models import Product

# Create your models here.

class Cart(models.Model):
    user = models.OneToOneField(
        User,
        on_delete = models.CASCADE,
        related_name = 'cart',
    )

    created_at = models.DateTimeField(
        auto_now_add = True
    )

    def total_price(self):
        sum_price = 0
        items = self.items.all()
        for item in items:
            sum_price += item.subtotal()
        return sum_price

    def total_product(self):
        products = 0
        for item in self.items.all():
            products += item.quantity
        return products

class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete = models.CASCADE,
        related_name = 'items'
    )

    product = models.ForeignKey(
        Product,
        on_delete = models.CASCADE,
    )

    quantity = models.PositiveIntegerField(
        default = 1
    )

    def subtotal(self):
        return self.product.price * self.quantity
 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ['cart', 'product'],
                name = 'unique_cart_product',
            ),
        ]
