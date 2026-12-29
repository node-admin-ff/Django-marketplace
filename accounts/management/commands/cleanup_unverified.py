# accounts/management/commands/cleanup_unverified.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = "24 soatdan ortiq vaqt davomida emailini tasdiqlamagan vaqtinchalik akkauntlarni tozalaydi"

    def handle(self, *args, **options):
        now = timezone.now()
        user_cutoff = now - timedelta(hours=24)

        # To'g'rilangan filtr (products__isnull olib tashlandi, shop va reviews qoldi):
        expired_users = User.objects.filter(
            is_email_verified=False,
            is_superuser=False,
            is_staff=False,
            date_joined__lt=user_cutoff,
            shop__isnull=True,     # Do'koni bo'lmagan (shop maydoni orqali)
            reviews__isnull=True,  # Yozgan sharhlari bo'lmagan
        )

        deleted_count, _ = expired_users.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Tozalash yakunlandi: {deleted_count} ta vaqtinchalik foydalanuvchi tozalandi."
            )
        )

