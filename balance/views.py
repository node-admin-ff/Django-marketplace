from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Balance, Transaction, WithdrawalRequest
from .forms import DepozitForm, VerifyWithdrawalCode, WithdrawalForm
from django.utils import timezone
from datetime import timedelta
from django.contrib import messages
import random
from django.core.mail import send_mail
from django.conf import settings
from django.http import Http404
from django.db import transaction

@login_required
def wallet(request):
    balance, created = Balance.objects.get_or_create(user=request.user)
    transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'balance/wallet.html', {'balance': balance, 'transactions': transactions})

@login_required
def depozit(request):
    balance, created = Balance.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = DepozitForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    tr = Transaction.objects.create(
                        user=request.user,
                        amount=form.cleaned_data.get('amount'),
                        type=Transaction.Type.DEPOZIT,)
                    if not tr.apply_to_balance():
                        raise ValueError('Transaksiya bajarilmadi')
                return redirect('wallet')
            except Exception as e:
                messages.error(request, str(e) or 'Xatolik yuz berdi')
                return redirect('wallet')
    else:
        form = DepozitForm()
    return render(request, 'balance/depozit.html', {'balance': balance, 'form': form})

@login_required
def withdrawal(request):
    balance, created = Balance.objects.get_or_create(user=request.user)
    expiration_time = timezone.now() - timedelta(minutes=5)
    WithdrawalRequest.objects.filter(
        user=request.user,
        is_confirmed=False,
        created_at__lt=expiration_time
    ).delete()
    
    if request.method=='POST':
        if WithdrawalRequest.objects.filter(
            user=request.user,
            is_confirmed=False
        ).exists():
            messages.error(request, 'Sizda allaqachon sorov mavjud.')
            return redirect('withdrawal')
        
        form = WithdrawalForm(request.POST, user=request.user)
        if form.is_valid():
            withdrawal_request = WithdrawalRequest.objects.create(
                user=request.user,
                amount=form.cleaned_data.get('amount'),
                code=str(random.randint(100000, 999999)),)
            send_mail(
                subject=f'{withdrawal_request.amount} som yechish uchun sorov',
                message=f'Sizning tasdiqlash kodingiz {withdrawal_request.code} \nKod 5 daqiqa amal qiladi.',
                from_email = settings.DEFAULT_FROM_EMAIL,
                recipient_list = [request.user.email],
                fail_silently = False,
            )
            
            request.session['withdrawal_request_id'] = withdrawal_request.id
            request.session['user_email'] = request.user.email
            return redirect('verify_withdrawal')
    else:
        form = WithdrawalForm(user=request.user)
    
    return render(request, 'balance/withdrawal.html', {'balance': balance, 'form': form})

@login_required
def verify_withdrawal(request):
    email = request.session.get('user_email')
    wr_id = request.session.get('withdrawal_request_id')
    withdrawal_request = WithdrawalRequest.objects.filter(
        user=request.user,
        id=wr_id,
        is_confirmed=False
    ).last()
    
    if not withdrawal_request or withdrawal_request.is_expired():
        raise Http404('Faol sorov topilmadi.')

    if request.method=='POST':
        form = VerifyWithdrawalCode(request.POST, wr = withdrawal_request)
        if form.is_valid():
            try:
                with transaction.atomic():
                    locked_wr = WithdrawalRequest.objects.select_for_update().get(id=withdrawal_request.id, user=request.user, is_confirmed=False)
                    if locked_wr.is_expired():
                        raise ValueError('Tasdiqlash kodini mudati otgan')
                    tr = Transaction.objects.create(
                        user=request.user,
                        amount=locked_wr.amount,
                        type=Transaction.Type.WITHDRAWAL)
                    if not tr.apply_to_balance():
                        raise ValueError('Tranzaksiya bajarilmadi.')
                    locked_wr.is_confirmed=True
                    locked_wr.save(update_fields=['is_confirmed'])
                    request.session.pop('withdrawal_request_id', None)
                    messages.success(request, 'Pul yechish sorovi muvaffaqiyatli tasdiqlandi.')
                return redirect('wallet')
            except WithdrawalRequest.DoesNotExist:
                messages.warning(request, 'Ushbu sorov allaqachon tasdiqlangan')
                return redirect('wallet')
            except Exception as e:
                messages.error(request, str(e) or 'Balans yetarli emas.')
                return redirect('wallet')
    else:
        form = VerifyWithdrawalCode(wr=withdrawal_request)
    
    context = {
        'email': email,
        'withdrawal_request': withdrawal_request,
        'form': form,
    }
    return render(request, 'balance/verify_withdrawal_code.html', context)
