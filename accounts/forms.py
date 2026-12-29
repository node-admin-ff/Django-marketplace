from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()

class ProfileForm(forms.ModelForm):
    phone_number = forms.CharField(max_length=9, required=False)
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'birth_date', 'phone_number']
    
    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        
        if phone:
            if not phone.isdigit() or len(phone) != 9:
                raise forms.ValidationError('Raqam notogri formatda kiritildi.')
            full_phone_number = f'+998{phone}'
            if User.objects.filter(phone_number=full_phone_number).exclude(id=self.instance.id).exists():
                raise forms.ValidationError(f'{full_phone_number} raqam bilan allaqachon hisob mavjud.')
            return full_phone_number
        return phone
