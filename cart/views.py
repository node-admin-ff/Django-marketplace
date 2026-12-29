from django.shortcuts import render, get_object_or_404, redirect
from . models import Cart, CartItem
from products.models import Product
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def cart_detail(request):
	cart, created = Cart.objects.get_or_create(user=request.user)
	items = cart.items.all()
	return render(request, 'cart/cart_detail.html', {'items': items, 'cart': cart})

@login_required
def add_cart(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_active=True
    )

    if product.stock == 0:
        messages.warning(
            request,
            "Ushbu mahsulot do‘konda tugagan."
        )
        return redirect('cart_detail')

    cart, cart_created = Cart.objects.get_or_create(
        user=request.user
    )

    item, item_created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )

    if not item_created:
        if item.quantity < product.stock:
            item.quantity += 1
            item.save()
        else:
            messages.warning(
                request,
                f"Omborda jami {product.stock} dona mahsulot bor."
            )

    return redirect('cart_detail')
@login_required
def cart_remove(request, slug):
    item = get_object_or_404(CartItem, product__slug=slug, cart__user=request.user)
    item.delete()
    return redirect('cart_detail')

@login_required
def cart_reducing(request, slug):
    item = get_object_or_404(CartItem, product__slug=slug, cart__user=request.user)
    if not item.product.is_active:
        messages.warning(
            request,
            'Ushbu mahsulot sotuvda emas.'
        )
    elif item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()
    return redirect('cart_detail')

@login_required
def cart_increasing(request, slug):
    item = get_object_or_404(CartItem, product__slug=slug, cart__user=request.user)
    if not item.product.is_active:
        messages.warning(
            request,
            'Ushbu mahsulot sotuvda emas.'
        )
    elif item.quantity < item.product.stock:
        item.quantity += 1
        item.save()
    else:
        messages.warning(request, 'Dokonda boshqa mahsulot qolmadi.')
    return redirect('cart_detail')

@login_required
def delete_selected_items(request):
    if request.method == 'POST':
        item_ids = request.POST.getlist('selected_items')
        
        if item_ids:
            CartItem.objects.filter(
                id__in=item_ids, 
                cart__user=request.user
            ).delete()
            
            messages.success(request, "Tanlangan mahsulotlar savatdan o'chirildi.")
        else:
            messages.warning(request, "O'chirish uchun hech qanday mahsulot tanlanmagan.")
            
    return redirect('cart_detail')

