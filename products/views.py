from django.shortcuts import render, get_object_or_404, redirect
from .models import Product
from django.contrib.auth.decorators import login_required
from shops.models import Shop
from category.models import Category
from django.utils.text import slugify
from django.contrib import messages
from django.db.models import Avg, Count
from decimal import Decimal, InvalidOperation

def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('shop'),
        slug=slug,
        is_active=True
    )

    reviews = product.reviews.select_related('user').order_by('-created_at')

    stats = reviews.aggregate(
        avg_rating=Avg('rating'),
        total_count=Count('id')
    )

    context = {
        'product': product,
        'reviews': reviews,
        'average': stats['avg_rating'] or 0,
        'reviews_count': stats['total_count'] or 0,
    }
    return render(request, 'products/product_detail.html', context)

@login_required
def active_products(request):
    if Shop.objects.filter(owner=request.user).exists():
        shop = get_object_or_404(Shop, owner=request.user)
        active_products = shop.products.filter(is_active=True)
        return render(request, 'products/active_products.html', {'active_products': active_products, 'shop': shop})
    else:
        return redirect('shop')

@login_required
def inactive_products(request):
    if Shop.objects.filter(owner=request.user).exists():
        shop = get_object_or_404(Shop, owner=request.user)

        inactive_products = shop.products.filter(is_active=False)

        return render(
            request,
            'products/inactive_products.html',
            {
                'inactive_products': inactive_products,
                'shop': shop,
            }
        )
    else:
        return redirect('shop')

@login_required
def create_product(request):
    if Shop.objects.filter(owner=request.user).exists():
        if request.method=='POST':
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            image = request.POST.get('image', '').strip()
            price = request.POST.get('price', '').strip()
            stock = request.POST.get('stock', '').strip()
            category_id = request.POST.get('category')

            if name and description and price and stock and category_id:
                try:
                    price = Decimal(price)
                    stock = int(stock)
                    if not price.is_finite() or price < 0 or stock < 0:
                        raise ValueError
                except (ValueError, TypeError, InvalidOperation):
                    messages.error(request, "Raqam xato kiritildi.")
                    return render(request, 'products/create_product.html')

                category = get_object_or_404(Category, id=category_id)
                shop = get_object_or_404(Shop, owner=request.user)

                if stock > 0:
                    product = Product.objects.create(
                        name = name,
                        description = description,
                        price = price,
                        image = image,
                        category = category,
                        shop = shop,
                        stock = stock,
                        is_active = True
                    )
                    return redirect('active_products')

                else:
                    product = Product.objects.create(
                        name = name,
                        description = description,
                        price = price,
                        image = image,
                        category = category,
                        shop = shop,
                        stock = stock,
                        is_active = False
                    )
                    return redirect('inactive_products')

            else:
                messages.error(request, "Bo'sh maydonlarni toldiring.")
                return render(request, 'products/create_product.html')
        else:
            categories = Category.objects.filter(children__isnull=True)
            return render(request, 'products/create_product.html', {'categories': categories})
    else:
        return redirect('shop')

@login_required
def edit_product(request, slug):
    shop = get_object_or_404(Shop, owner=request.user)
    product = get_object_or_404(Product, slug=slug, shop=shop)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            product.delete()
            messages.success(request, "Mahsulot muvaffaqiyatli o'chirildi.")
            return redirect('shop')
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.POST.get('image', '').strip()
        price = request.POST.get('price', '').strip()
        stock = request.POST.get('stock', '').strip()
        category_id = request.POST.get('category')
        status_input = request.POST.get('is_active_status')  
        is_active_requested = True if status_input == 'on' else False

        if name and description and price and stock and category_id:
            try:
                price = Decimal(price)
                stock = int(stock)
                if not price.is_finite() or price < 0 or stock < 0:
                    raise ValueError
            except (ValueError, TypeError, InvalidOperation):
                messages.error(request, "Narx yoki soni noto'g'ri formatda kiritildi.")
                categories = Category.objects.filter(children__isnull=True)
                return render(request, 'products/edit_product.html', {'product': product, 'categories': categories})

            category = get_object_or_404(Category, id=category_id)

            product.name = name
            product.description = description
            product.image = image
            product.price = price
            product.stock = stock
            product.category = category
            
            if is_active_requested and stock > 0:
                product.is_active = True
            else:
                product.is_active = False
            
            product.slug = slugify(name, allow_unicode=True)
            
            product.save()
            messages.success(request, "Mahsulot muvaffaqiyatli yangilandi.")
            
            if product.is_active:
                return redirect('active_products')
            else:
                return redirect('inactive_products')
        else:
            messages.error(request, "Iltimos, barcha majburiy maydonlarni to'ldiring.")
            
    categories = Category.objects.filter(children__isnull=True)
    context = {
            'product': product,
        'categories': categories,
    }
    return render(request, 'products/edit_product.html', context)
