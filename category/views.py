from django.shortcuts import render, get_object_or_404
from .models import Category
from products.models import Product  # Mahsulot modelingiz

# category/views.py ichidagi categories funksiyasiga 'has_direct_products' qo'shamiz
def categories(request):
    main_categories = Category.objects.filter(parent=None, is_active=True)
    
    selected_slug = request.GET.get('menu')
    if selected_slug:
        current_category = get_object_or_404(Category, slug=selected_slug, is_active=True)
    else:
        current_category = main_categories.first()

    children = current_category.children.filter(is_active=True) if current_category else []
    
    # YANGI TEKSHIRUV: Shu ota kategoriyaning o'zida to'g'ridan-to'g'ri faol mahsulotlar bormi?
    has_direct_products = False
    if current_category:
        has_direct_products = current_category.products.filter(is_active=True).exists()

    context = {
        'main_categories': main_categories,
        'current_category': current_category,
        'children': children,
        'has_direct_products': has_direct_products,  # shablonga uzatamiz
    }
    return render(request, 'category/categories.html', context)


# 2. Eng quyi subkategoriyaga kirgandagi mahsulotlar ro'yxati
def subcategory_detail(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    # Faqat faol mahsulotlarni chiqaramiz
    products = category.products.filter(is_active=True)

    return render(request, 'category/subcategory_detail.html', {
        'category': category, 
        'products': products
    })


# category/views.py ichidagi all_products funksiyasini yangilaymiz
def all_products(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    
    # 1. Ota kategoriyaning hamma faol bolalarini ID raqamlarini olamiz
    child_ids = category.children.filter(is_active=True).values_list('id', flat=True)
    
    if child_ids.exists():
        # 1-Ssenariy: Agar subkategoriyalar bo'lsa, ularning hamma mahsulotlarini N+1 muammosiz olamiz
        products = Product.objects.filter(category_id__in=child_ids, is_active=True)
    else:
        # 2-Ssenariy: Agar subkategoriya bo'lmasa (Yassi bo'lim), shu ota kategoriyaning o'zidan qidiramiz
        products = Product.objects.filter(category=category, is_active=True)

    # 3-Ssenariy: Agar ikkala holatda ham mahsulot mutlaqo topilmasa
    if not products.exists():
        msg = "Bu bo'limda mahsulotlar yo'q"
        return render(request, 'category/all_products.html', {
            'message': msg, 
            'category': category,
            'products': None
        })
        
    return render(request, 'category/all_products.html', {
        'category': category, 
        'products': products
    })

