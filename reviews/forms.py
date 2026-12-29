from django import forms
from orders.models import OrderItem, ShopOrder
from .models import Review


class ReviewForm(forms.ModelForm):
    product_id = forms.IntegerField(min_value=1)

    class Meta:
        model = Review
        fields = ['rating', 'comment']

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['rating'].error_messages = {
            'required': "Iltimos, mahsulotga 1 dan 5 gacha baho bering.",
            'invalid_choice': "Baholash 1 dan 5 yulduzgacha bo'lishi kerak.",
        }
        self.fields['comment'].error_messages = {
            'required': "Iltimos, mahsulot haqida qisqacha fikr yozing.",
            'max_length': "Izoh matni 500 ta belgidan oshmasligi kerak.",
        }

    def clean_comment(self):
        comment = self.cleaned_data.get('comment', '').strip()
        if not comment:
            raise forms.ValidationError("Iltimos, mahsulot haqida qisqacha fikr yozing.")
        return comment

    def clean(self):
        cleaned_data = super().clean()
        product_id = cleaned_data.get('product_id')

        if not product_id or not self.user:
            return cleaned_data

        # 1. Foydalanuvchi bu mahsulotni rostdan ham sotib olgan va qabul qilganmi?
        has_purchased = OrderItem.objects.filter(
            shop_order__main_order__user=self.user,
            shop_order__status=ShopOrder.Status.DELIVERED,
            product_id=product_id,
        ).exists()

        if not has_purchased:
            raise forms.ValidationError(
                "Siz faqat o'zingiz xarid qilgan va yetkazib berilgan mahsulotga sharh yoza olasiz."
            )

        # 2. Avval sharh yozgan-yozmaganini tekshirish
        if Review.objects.filter(user=self.user, product_id=product_id).exists():
            raise forms.ValidationError("Siz bu mahsulotga allaqachon sharh yozgansiz.")

        return cleaned_data

    def save(self, commit=True):
        review = super().save(commit=False)
        review.user = self.user
        review.product_id = self.cleaned_data['product_id']
        if commit:
            review.save()
        return review

