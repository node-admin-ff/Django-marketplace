from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from reviews.models import Review
from .models import Shop
from django.db.models import Avg, Count
from orders.models import ShopOrder

@login_required
def shop(request):
    shop = Shop.objects.filter(owner=request.user).first()

    shop_rating = 0
    reviews_count = 0
    pending_orders_count = 0

    if shop:
        rating_stats = Review.objects.filter(product__shop=shop).aggregate(
            avg_rating=Avg('rating'),
            reviews_count=Count('id'),
        )
        shop_rating = rating_stats['avg_rating'] or 0
        reviews_count = rating_stats['reviews_count'] or 0

        pending_orders_count = ShopOrder.objects.filter(
            shop=shop,
            status=ShopOrder.Status.PENDING,
        ).count()

    context = {
        'shop': shop,
        'shop_rating': shop_rating,
        'reviews_count': reviews_count,
        'pending_orders_count': pending_orders_count,
    }
    return render(request, 'shops/shop.html', context)

@login_required
def create_shop(request):
    if request.method == 'POST':
        shop_name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()

        if Shop.objects.filter(owner=request.user).exists():
            messages.error(request, 'Sizda allaqachon do‘kon mavjud.')
            return redirect('shop')

        if Shop.objects.filter(name=shop_name).exists():
            messages.error(
                request,
                'Bu nomdagi do‘kon allaqachon mavjud.'
            )
            return render(request, 'shops/create_shop.html')

        new_shop = Shop.objects.create(
            name=shop_name,
            description=description,
            owner=request.user,
        )

        messages.success(
            request,
            'Do‘kon muvaffaqiyatli yaratildi.'
        )

        return redirect('shop')

    return render(request, 'shops/create_shop.html')

@login_required
def edit_shop(request):
    if Shop.objects.filter(owner=request.user).exists():
        shop = get_object_or_404(Shop, owner=request.user)
    else:
        return redirect('shop')

    if request.method=='POST':
        logo = request.POST.get('logo', '').strip()
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        if Shop.objects.filter(name=name).exclude(owner=request.user).exists():
            messages.error(request, 'Bu nom bilan dokon mavjud',)
            return render(request, 'shops/edit_shop.html', {'shop': shop})

        shop.name = name
        shop.logo = logo
        shop.description = description
        shop.save()
        return redirect('shop')

    else:
        return render(request, 'shops/edit_shop.html', {'shop': shop})

def public_shop(request, slug):
    shop = get_object_or_404(Shop, slug=slug)
    if shop.owner == request.user:
        return redirect('shop')

    products = shop.products.filter(is_active=True)

    rating_stats = Review.objects.filter(product__shop=shop).aggregate(
        avg_rating=Avg('rating'),
        reviews_count=Count('id')
    )

    context = {
        'shop': shop,
        'products': products,
        'shop_rating': rating_stats['avg_rating'] or 0,
        'reviews_count': rating_stats['reviews_count'] or 0,
    }
    return render(request, 'shops/public_shop.html', context)
