from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.contrib import messages
from django.db import transaction
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from collections import defaultdict
from django.urls import reverse

from cart.models import Cart, CartItem
from balance.models import Transaction, Balance
from products.models import Product
from .models import MainOrder, ShopOrder, OrderItem
from .forms import CheckoutForm, PlaceOrderForm

@login_required
def checkout(request):
    if request.method == 'POST':
        cart = get_object_or_404(Cart, user=request.user)
        form = CheckoutForm(request.POST, cart=cart, user=request.user)
        
        if form.is_valid():
            selected_items = form.cleaned_data.get('selected_items')
            total_price = form.total_price
            phone = request.user.phone_number or ''
            if phone.startswith('+998'):
                phone = phone[4:]
            form = PlaceOrderForm(initial={
                'first_name':request.user.first_name,
                'last_name':request.user.last_name,
                'phone':phone
            })
            context = {
                'selected_items': selected_items,
                'total_price': total_price,
                'form': form,
            }
            checkout_data = {
                'item_ids': [item.id for item in selected_items],
            }
            request.session['checkout_info'] = checkout_data
            return render(request, 'orders/place_order.html', context)
        else:
            for error in form.errors.get('__all__', []):
                messages.error(request, error)
            return redirect('cart_detail')
    return redirect('cart_detail')

@login_required
def place_order(request):
    if request.method == 'POST':
        cart = get_object_or_404(Cart, user=request.user)
        checkout_info = request.session.get('checkout_info')
        form = PlaceOrderForm(request.POST, session_data=checkout_info, user=request.user, cart=cart)
        if form.is_valid():
            total_price = form.cleaned_data.get('total_price')
            selected_items = form.cleaned_data.get('selected_items')
            try:
                with transaction.atomic():
                    main_order = form.save(commit=False)
                    main_order.user = request.user
                    main_order.total_price = total_price
                    main_order.save()
                
                    shop_items = defaultdict(list)
                    for item in selected_items:
                        shop_items[item.product.shop].append(item)
                
                    shop_orders_to_create = []
                    for shop, items in shop_items.items():
                        total_price = sum(item.subtotal() for item in items)
                        shop_orders_to_create.append(
                            ShopOrder(
                                main_order=main_order,
                                shop=shop,
                                total_price=total_price,
                                status=ShopOrder.Status.PENDING
                            )
                        )
                    shop_orders_created = ShopOrder.objects.bulk_create(shop_orders_to_create, ignore_conflicts=False)
                    order_item_to_create = []
                    for shop_order in shop_orders_created:
                        items = shop_items.get(shop_order.shop, [])
                        for item in items:
                            product = item.product
                            updated_count = Product.objects.filter(id=product.id, stock__gte=item.quantity).update(stock=F('stock') - item.quantity)
                            if updated_count == 0:
                                raise ValidationError('Dokonda mahsulot yetarli emas.')
                            Product.objects.filter(id=product.id, stock=0).update(is_active=False)
                            order_item_to_create.append(
                                OrderItem(
                                    shop_order=shop_order,
                                    product=item.product,
                                    product_name=item.product.name,
                                    price=item.product.price,
                                    quantity=item.quantity,
                                )
                            )
                    OrderItem.objects.bulk_create(order_item_to_create,ignore_conflicts=False)
                    payment = Transaction.objects.create(
                        user=request.user,
                        amount=main_order.total_price,
                        type=Transaction.Type.FROZEN,
                        order=main_order
                    )
                    success = payment.apply_to_balance()
                    if not success:
                        raise ValidationError('Mablag yetarli emas.')
                    selected_items.delete()
                    if 'checkout_info' in request.session:
                        del request.session['checkout_info']
                    return redirect('buyer_order')
            except Exception as e:
                messages.error(request, f'Xatolik yuz berdi {str(e)}')
                context = {
                    'form': form,
                    'selected_items': selected_items,
                    'total_price': total_price,
                }
                return render(request, 'orders/place_order.html', context)
        else:
            for error in form.errors.get('__all__', []):
                messages.error(request, error)
            return redirect('cart_detail')
    return redirect('cart_detail')

class BuyerOrderView(LoginRequiredMixin, View):
    def get(self, request):
        page_name = request.GET.get('tab', 'pending')
        handler = getattr(self, f'get_{page_name}', self.page_404)
        return handler(request, page_name=page_name)
    
    def post(self, request):
        action = request.POST.get('action')
        handler = getattr(self, f'post_{action}', None)
        if handler:
            return handler(request)
        return redirect('buyer_order')
    
    def get_pending(self, request, page_name):
        template = f'orders/{page_name}.html'
        time = timezone.now() - timedelta(days=3)
        new_orders = ShopOrder.objects.filter(
            main_order__user=request.user,
            main_order__created_at__gte=time,
            status=ShopOrder.Status.PENDING
        )
        old_orders = ShopOrder.objects.filter(
            main_order__user=request.user,
            main_order__created_at__lte=time,
            status=ShopOrder.Status.PENDING
        )
        context = {
            'new_orders': new_orders,
            'old_orders': old_orders,
            'current_tab': page_name
        }
        return render(request, template, context)
    
    def get_shipped(self, request, page_name):
        template = f'orders/{page_name}.html'
        orders = ShopOrder.objects.filter(
            main_order__user=request.user,
            status=ShopOrder.Status.SHIPPED
        )
        context = {
            'orders': orders,
            'current_tab': page_name
        }
        return render(request, template, context)
    
    def get_completed(self, request, page_name):
        template = f'orders/{page_name}.html'
        orders = ShopOrder.objects.filter(
            main_order__user=request.user,
            status__in=[ShopOrder.Status.DELIVERED, ShopOrder.Status.CANCELLED]
        ).order_by('-main_order__created_at')
        context = {
            'orders': orders,
            'current_tab': page_name
        }
        return render(request, template, context)
    
    def post_cancel(self, request):
        shop_order_ids = request.POST.getlist('shop_order_ids')
        if not shop_order_ids:
            messages.error(request, 'Buyurtmalar tanlanmagan.')
            return redirect('buyer_order')
        success = ShopOrder.cancel_order(user=request.user, shop_order_ids=shop_order_ids)
        if success:
            messages.success(request, 'Tanlangan buyurtmalar bekor qilindi.')
            return redirect('buyer_order')
        else:
            messages.error(request, 'Kutilmagan xatolik.')
            return redirect('buyer_order')
    
    def post_accept(self, request):
        shop_order_ids = request.POST.getlist('shop_order_ids')
        if not shop_order_ids:
            messages.error(request, 'Buyurtmalar tanlanmagan.')
            return redirect('buyer_order')
        
        success = ShopOrder.accept_order(shop_order_ids=shop_order_ids, user=request.user)
        if success:
            messages.success(request, 'Xarid muvaffaqiyatli amalga oshdi.')
            return redirect(f"{reverse('buyer_order')}?tab=shipped")
        else:
            messages.error(request, 'Kutilmagan xatolik qaytadan urining.')
            return redirect('buyer_order')
    
    def page_404(self, request, page_name):
        return render(request, 'orders/page_404.html',{'page_name': page_name}, status=404)

class ShopOrderDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        shop_order = get_object_or_404(
            ShopOrder.objects.prefetch_related('items__product').select_related('main_order', 'shop'),
            Q(main_order__user=request.user) | Q(shop__owner=request.user),
            id=pk
        )

        is_seller = (shop_order.shop.owner_id == request.user.id)
        limit = timezone.now() - timedelta(days=3)

        can_seller_cancel = is_seller and (
            shop_order.status == ShopOrder.Status.PENDING or
            (shop_order.status == ShopOrder.Status.SHIPPED and shop_order.shipped_at and shop_order.shipped_at <= limit)
        )

        context = {
            'shop_order': shop_order,
            'order_items': shop_order.items.all(),
            'is_seller': is_seller,
            'can_seller_cancel': can_seller_cancel,
        }
        return render(request, 'orders/shop_order_detail.html', context)

class SellerOrderView(LoginRequiredMixin, View):
    ALLOWED_TABS = {'pending', 'shipped', 'completed'}
    def get(self, request):
        page_name = request.GET.get('tab', 'pending')
        if page_name not in self.ALLOWED_TABS:
            return self.page404(request, page_name=page_name)
        handler = getattr(self, f'get_{page_name}')
        return handler(request, page_name=page_name)
    
    def post(self, request):
        action = request.POST.get('action')
        handler = getattr(self, f'post_{action}', None)
        if handler:
            return handler(request)
        return redirect('seller_order')
    
    def get_pending(self, request, page_name):
        template = f'orders/seller/{page_name}.html'
        orders = ShopOrder.objects.filter(
            shop__owner=request.user,
            status=ShopOrder.Status.PENDING).order_by('-main_order__created_at')
        return render(request, template, {'orders': orders, 'current_tab': page_name})
    
    def get_shipped(self, request, page_name):
        template = f'orders/seller/{page_name}.html'
        limit = timezone.now() - timedelta(days=3)
        new_orders = ShopOrder.objects.filter(
            shop__owner=request.user,
            status=ShopOrder.Status.SHIPPED,
            shipped_at__gte=limit,
        ).order_by('-main_order__created_at')
        old_orders = ShopOrder.objects.filter(
            shop__owner=request.user,
            status=ShopOrder.Status.SHIPPED,
            shipped_at__lt=limit,
        ).order_by('-main_order__created_at')
        context = {'new_orders': new_orders, 'old_orders': old_orders, 'current_tab': page_name}
        return render(request, template, context)
    
    def get_completed(self, request, page_name):
        template = f'orders/seller/{page_name}.html'
        orders = ShopOrder.objects.filter(
            shop__owner=request.user,
            status__in=[ShopOrder.Status.DELIVERED, ShopOrder.Status.CANCELLED]
        ).order_by('-main_order__created_at')
        context = {'orders': orders, 'current_tab': page_name}
        return render(request, template, context)
    
    def _get_clean_ids(self, request):
        raw_ids = request.POST.getlist('order_ids')
        return list({int(i) for i in raw_ids if i.isdigit()})
    def post_accept(self, request):
        order_ids = self._get_clean_ids(request)
        if not order_ids:
            messages.warning(request, 'Buyurtmalar tanlanmagan')
            return redirect('seller_order')
        success, updated_count = ShopOrder.confirm_order(user=request.user, order_ids=order_ids)
        if success:
            messages.success(request, f'{updated_count} ta buyurtma muvaffaqiyatli yuborildi.')
            return redirect('seller_order')
        else:
            messages.error(request, 'Kutilmagan xatolik. Qaytadan urining.')
            return redirect('seller_order')
    
    def post_cancel(self, request):
        current_tab = request.POST.get('tab', 'pending')
        redirect_url = f'{reverse("seller_order")}?tab={current_tab}' if current_tab in self.ALLOWED_TABS else reverse('seller_order')
        order_ids = self._get_clean_ids(request)
        if not order_ids:
            messages.warning(request, 'Buyurtmalar tanlanmagan.')
            return redirect(redirect_url)
        success, cancelled_count = ShopOrder.reject_order(user=request.user, order_ids=order_ids)
        if success:
            messages.success(request, f'{cancelled_count} ta buyurtma bekor qilindi.')
        else:
            messages.error(request, 'Kutilmagan xatolik. Qaytadan urining.')
        return redirect(redirect_url)
    
    def page404(self, request, page_name):
        return render(request, 'orders/page_404.html', {'page_name': page_name}, status=404)

