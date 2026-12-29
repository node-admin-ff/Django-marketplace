from django.db import models
from accounts.models import User
from django.utils.text import slugify

# Create your models here.

class Shop(models.Model):
    name = models.CharField(max_length=150, unique = True)
    slug = models.SlugField(unique=True, allow_unicode=True,)
    description = models.TextField()
    logo = models.CharField(max_length = 225, blank = True)
    created_at = models.DateTimeField(auto_now_add=True)
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='shop')

    def __str__(self):
        return f'{self.name} ({self.owner.username})'
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)
