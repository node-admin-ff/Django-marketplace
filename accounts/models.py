from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
import random
from django.utils import timezone
from datetime import timedelta


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Superuser yaratilganda OTP kutilmaydi (is_otp_pending=False)
        extra_fields.setdefault('is_email_verified', True)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        BUYER = 'buyer', 'Buyer'
        SELLER = 'seller', 'Seller'

    phone_number = models.CharField(max_length=13, blank=True, null=True)
    birth_date = models.DateField(blank=True, null=True)
    is_email_verified = models.BooleanField(default=False)

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.BUYER,
    )

    objects = CustomUserManager()


class EmailOTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otps')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_valid(self):
        # Kod 5 daqiqa davomida amal qiladi va hali ishlatilmagan bo'lishi kerak
        now = timezone.now()
        return not self.is_used and (now - self.created_at) < timedelta(minutes=5)

    @classmethod
    def generate_otp(cls, user):
        # Eski ishlatilmagan kodlarni ishlatilgan deb belgilash
        cls.objects.filter(user=user, is_used=False).update(is_used=True)

        # 6 xonali tasodifiy kod hosil qilish
        code = str(random.randint(100000, 999999))
        return cls.objects.create(user=user, code=code)

