from django.db import models
from accounts.models import User
from products.models import Product

# Create your models here.

class Review(models.Model):

    class Rating(models.IntegerChoices):
        ONE = 1, '1 yulduz'
        TWO = 2, '2 yulduz'
        THREE = 3, '3 yulduz'
        FOUR = 4, '4 yulduz'
        FIVE = 5, '5 yulduz'

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ['user', 'product'],
                name = 'user_product_review',
            ),
        ]

    user = models.ForeignKey(
        User,
        on_delete = models.SET_NULL,
        null = True,
        blank = True,
        related_name = 'reviews',
    )

    product = models.ForeignKey(
        Product,
        on_delete = models.CASCADE,
        related_name = 'reviews',
    )

    rating = models.IntegerField(
        choices = Rating.choices,
    )

    comment = models.TextField(
        max_length = 500,
    )

    created_at = models.DateTimeField(
        auto_now_add = True,
    )
