from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError
from django.db.models import Exists, OuterRef
from django.shortcuts import redirect, render
from django.views import View

from orders.models import OrderItem, ShopOrder
from .forms import ReviewForm
from .models import Review
from django.db.models import Avg, Count
from shops.models import Shop

class UserReviewsView(LoginRequiredMixin, View):
    ALLOWED_TABS = {'unreviewed', 'reviewed'}

    def get(self, request):
        tab = request.GET.get('tab', 'unreviewed')
        if tab not in self.ALLOWED_TABS:
            return render(request, 'orders/page_404.html', {'page_name': tab}, status=404)

        if tab == 'reviewed':
            reviews = (
                Review.objects.filter(user=request.user)
                .select_related('product', 'product__shop')
                .order_by('-created_at')
            )
            return render(request, 'reviews/reviewed_list.html', {
                'reviews': reviews,
                'current_tab': 'reviewed',
            })

        already_reviewed = Review.objects.filter(
            user=request.user,
            product_id=OuterRef('product_id'),
        )

        unreviewed_items = (
            OrderItem.objects.filter(
                shop_order__main_order__user=request.user,
                shop_order__status=ShopOrder.Status.DELIVERED,
                product__isnull=False,
            )
            .exclude(Exists(already_reviewed))
            .select_related('product', 'shop_order__shop')
            .order_by('-shop_order__main_order__created_at')
        )

        seen_products = set()
        unique_items = []
        for item in unreviewed_items:
            if item.product_id not in seen_products:
                seen_products.add(item.product_id)
                unique_items.append(item)

        return render(request, 'reviews/unreviewed_list.html', {
            'items': unique_items,
            'current_tab': 'unreviewed',
        })

    def post(self, request):
        form = ReviewForm(request.POST, user=request.user)

        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Sharhingiz muvaffaqiyatli qo'shildi!")
            except IntegrityError:
                messages.warning(request, "Siz bu mahsulotga allaqachon sharh yozgansiz.")
        else:
            first_error = next(iter(form.errors.values()))[0]
            messages.error(request, first_error)

        return redirect('user_reviews')

class ShopReviewsView(LoginRequiredMixin, View):
    def get(self, request):
        shop = Shop.objects.filter(owner=request.user).first()
        if not shop:
            return redirect('shop')

        reviews = (
            Review.objects.filter(product__shop=shop)
            .select_related('user', 'product')
            .order_by('-created_at')
        )

        # Umumiy statistika (filtrdan oldin hisoblanadi)
        stats = reviews.aggregate(
            avg_rating=Avg('rating'),
            total_count=Count('id'),
        )

        # Yulduz bo'yicha ixtiyoriy filtr (?rating=5)
        selected_rating = request.GET.get('rating', '')
        if selected_rating.isdigit() and int(selected_rating) in Review.Rating.values:
            reviews = reviews.filter(rating=int(selected_rating))

        context = {
            'shop': shop,
            'reviews': reviews,
            'shop_rating': stats['avg_rating'] or 0,
            'total_count': stats['total_count'] or 0,
            'selected_rating': selected_rating,
        }
        return render(request, 'reviews/shop_reviews.html', context)
