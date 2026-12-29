from django.shortcuts import render, redirect
from . models import User, EmailOTP
from django.contrib.auth import authenticate, login, logout
import uuid
from django.contrib.auth import login, get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from . forms import ProfileForm
from django.contrib.auth.decorators import login_required

def profile(request):
    return render(request, 'accounts/profile.html')

def logout_view(request):
    logout(request)
    return redirect('home')

User = get_user_model()

def request_otp_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if not email:
            messages.error(request, "Email manzilini kiriting.")
            return render(request, 'accounts/request_otp.html')
        user, created = User.objects.get_or_create(
            email = email,
            defaults = {
               'username': f"u_{uuid.uuid4().hex[:12]}",
                'is_email_verified': False
            }
        )
        otp_obj = EmailOTP.generate_otp(user)
        send_mail(
                subject="Kiring va tasdiqlang - Tasdiqlash kodi",
                 message=f"Sizning kirish kodingiz: {otp_obj.code}\nKod 5 daqiqa amal qiladi.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
        )
        request.session['otp_email'] = email
        return redirect('verify_otp')
    return render(request, 'accounts/request_otp.html')

def verify_otp_view(request):
    email = request.session.get('otp_email')
    if not email:
        return redirect('request_otp')
    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        user = User.objects.filter(email=email).first()
        if user:
            otp_obj = EmailOTP.objects.filter(user=user, code=code, is_used=False).order_by('-created_at').first()

            if otp_obj and otp_obj.is_valid():
                otp_obj.is_used = True
                otp_obj.save()
                user.is_email_verified = True
                user.save()
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                del request.session['otp_email']
                return redirect('profile')
            else:
                messages.error(request, "Xato yoki muddati o'tgan kod kiritildi.")
        else:
            messages.error(request, "Foydalanuvchi topilmadi.")
    return render(request, 'accounts/verify_otp.html', {'email': email})

@login_required
def edit_profile(request):
    if request.method=='POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Malumotlar muvaffaqiyatli yangilandi.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'accounts/edit_profile.html', {'form': form})

