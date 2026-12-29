from django import forms
from .models import Balance

class DepozitForm(forms.ModelForm):
    class Meta:
        model = Balance
        fields = ['amount']
    
    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount:
            if 10000 <= amount <= 50000000:
                return amount
            else:
                raise forms.ValidationError('Summa notogri kiritildi.')
        return amount

class WithdrawalForm(forms.Form):
    amount = forms.DecimalField(max_digits=12, decimal_places=2)

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        balance = getattr(self.user, 'balance', None)
        available = balance.amount if balance else 0

        if amount > available:
            raise forms.ValidationError('Mablag yetarli emas.')
        if amount < 100000 or amount > 50000000:
            raise forms.ValidationError('Notogri raqam kiritildi.')

        return amount

class VerifyWithdrawalCode(forms.Form):
    code = forms.CharField(max_length=6)
    
    def __init__(self, *args, wr=None, **kwargs):
        self.wr = wr
        super().__init__(*args, **kwargs)
    
    def clean_code(self):
        error = 'Sorov topilmadi.'
        code = self.cleaned_data.get('code')
        if code and code.isdigit() and len(code) == 6:
            if self.wr:
                if not self.wr.is_expired():
                    if self.wr.code == code:
                        return code
                    else:
                        raise forms.ValidationError(error)
                else:
                    raise forms.ValidationError('Sorov mudati tugadi.')
            else:
                raise forms.ValidationError(error)
        else:
            raise forms.ValidationError(error)
