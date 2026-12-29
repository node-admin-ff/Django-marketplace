from django.db import models
from shops.models import Shop
from category.models import Category
from django.core.validators import MinValueValidator
from django.utils.text import slugify

# Create your models here.

class ProductQuerySet(models.QuerySet):
    def available(self):
        return self.filter(is_active=True, stock__gt=0)

class Product(models.Model):
    objects = ProductQuerySet.as_manager()
    category = models.ForeignKey(
        Category, 
        on_delete = models.PROTECT, 
        related_name = 'products',
    )
    shop = models.ForeignKey(Shop, on_delete = models.CASCADE, related_name = 'products')
    name = models.CharField(max_length = 150)
    description = models.TextField()
    price = models.DecimalField(
        max_digits = 14,
        decimal_places = 2,
        validators = [MinValueValidator(0.00)],
        default = 0.00,
    )
    stock = models.PositiveIntegerField(
        default = 0,
    )
    image = models.CharField(max_length=250, blank = True)
    slug = models.SlugField(
        max_length = 150,
        unique = True,
        allow_unicode = True,
        blank = True,
    )
    is_active = models.BooleanField(default = True)
    created_at = models.DateTimeField(
        auto_now_add = True,
    )

    def __str__(self):
        return f'{self.name} ({self.shop.name})'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode = True)
        if self.stock == 0:
            self.is_active = False
        super().save(*args, **kwargs)

    @property
    def is_available(self):
        return self.is_active and self.stock > 0
