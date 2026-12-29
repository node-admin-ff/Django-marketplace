from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

class Balance(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name = 'balance')
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0)

class Transaction(models.Model):
    
    class Type(models.TextChoices):
        DEPOZIT = 'depozit', 'Toldirish'
        WITHDRAWAL = 'withdrawal', 'Chiqarish'
        BUY = 'buy', 'Xarid qilindi'
        SELL = 'sell', 'Sotildi'
        REFUND = 'refund', 'Qaytarildi'
        FROZEN = 'frozen', 'Muzlatildi'
        
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='transactions')
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2)
    type = models.CharField(
        max_length=20,
        choices=Type.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    order = models.ForeignKey('orders.MainOrder', on_delete=models.SET_NULL, null=True, blank=True, related_name='transaction')
    
    def __str__(self):
        return f"{self.user} — {self.type} — {self.amount}"

    def apply_to_balance(self):
        balance, _ = Balance.objects.get_or_create(user=self.user)
        
        if self.type in (self.Type.DEPOZIT, self.Type.REFUND, self.Type.SELL):
            balance.amount += self.amount
            balance.save()
            return True
        if self.type in (self.Type.WITHDRAWAL, self.Type.FROZEN):
            if balance.amount < self.amount:
                return False
            balance.amount -= self.amount
            balance.save()
            return True
        return False

class WithdrawalRequest(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='withdrawal_requests')
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2)
    code = models.CharField(max_length=6)
    is_confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_confirmed=False),
                name='unique_active_withdrawal_per_user'
            ),
        ]

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=5)

