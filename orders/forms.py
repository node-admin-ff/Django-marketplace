from django import forms
from cart.models import CartItem
from .models import MainOrder

class CheckoutForm(forms.Form):
    selected_items = forms.ModelMultipleChoiceField(
        queryset=CartItem.objects.none(),
        required=True,
        error_messages={'required': 'Mahsulotlar tanlanmagan.'}
    )
    
    def __init__(self, *args, cart=None, user=None, **kwargs):
        self.cart = cart
        self.user = user
        super().__init__(*args, **kwargs)
        
        if self.cart:
            self.fields['selected_items'].queryset=self.cart.items.all()
    
    def clean(self):
        cleaned_data = super().clean()
        selected_items = cleaned_data.get('selected_items')
        if not selected_items:
            raise forms.ValidationError('Mahsulotlar tanlanmadi.')
        own_shop_items = [item for item in selected_items if item.product.shop.owner_id == self.user.id]
        if own_shop_items:
            raise forms.ValidationError("Siz o'zingizning do'koningizdagi mahsulotlarni sotib ololmaysiz.")
        total_price = sum(item.subtotal() for item in selected_items)
        balance = getattr(self.user, 'balance', None)
        available = balance.amount if balance else 0
        
        if available < total_price:
            raise forms.ValidationError('Mablag yetarli emas.')
        self.total_price = total_price
        return cleaned_data

class PlaceOrderForm(forms.ModelForm):
    phone = forms.CharField(max_length=9)
    class Meta:
        model = MainOrder
        fields = ['first_name', 'last_name', 'phone', 'address']
    
    def __init__(self, *args, session_data=None, user=None, cart=None, **kwargs):
        self.session_data = session_data
        self.user = user
        self.cart = cart
        super().__init__(*args, **kwargs)
    
    def clean(self):
        cleaned_data = super().clean()
        phone = self.cleaned_data.get('phone')
        if not phone or len(phone) != 9 or not phone.isdigit():
            raise forms.ValidationError('Raqam notogri kiritildi.')
        phone = f'+998{phone}'
        if not self.session_data or 'item_ids' not in self.session_data:
            raise forms.ValidationError('Malumotlar topilmadi.')
        item_ids = self.session_data.get('item_ids')
        selected_items = self.cart.items.filter(id__in=item_ids)
        if not selected_items.exists():
            raise forms.ValidationError('Mahsulotlar topilmadi.')
        total_price = sum(item.subtotal() for item in selected_items)
        available = getattr(self.user, 'balance', None)
        available = available.amount if available else 0
        if available < total_price:
            raise forms.ValidationError('Mablag yetarli emas.')
        cleaned_data['phone'] = phone
        cleaned_data['selected_items'] = selected_items
        cleaned_data['total_price'] = total_price
        return cleaned_data

