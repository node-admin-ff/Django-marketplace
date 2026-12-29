from django.shortcuts import render
from products.models import Product

# Create your views here.

def home(request):
    query = request.GET.get('q', '')
    if query:
        products = Product.objects.filter(name__icontains=query).available()
    else:
        products = Product.objects.available()
    return render(request, 'core/home.html', {'products': products, 'query': query,})
