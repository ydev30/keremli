from django.shortcuts import render, get_object_or_404
from .models import Category, Product, OrderItem
from django.shortcuts import redirect
from .cart import Cart
from .forms import OrderCreateForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    
    # Check if a search query exists
    query = request.GET.get('query')
    if query:
        products = products.filter(name__icontains=query) # Case-insensitive search
        
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
        
    return render(request, 'store/product/list.html', {
        'category': category,
        'categories': categories,
        'products': products
    })

from .forms import ReviewForm

def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    reviews = product.reviews.all()
    related_products = Product.objects.filter(category=product.category, available=True).exclude(id=product.id)[:3]

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()
            messages.success(request, 'Thank you! Your review has been posted.')
            return redirect('store:product_detail', id=id, slug=slug)
    else:
        form = ReviewForm()
        
    return render(request, 'store/product/detail.html', {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'form': form
    })

def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.add(product=product)
    messages.success(request, f'Added {product.name} to your cart!') # ADD THIS
    return redirect('store:cart_detail')

def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    return redirect('store:cart_detail')

def cart_detail(request):
    cart = Cart(request)
    return render(request, 'store/cart_detail.html', {'cart': cart})

def order_create(request):
    cart = Cart(request)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False) # Create object but don't save to DB yet
            if request.user.is_authenticated:
                order.user = request.user # Link the order to the logged-in user
            order.save()
            for item in cart:
                OrderItem.objects.create(order=order,
                                        product=item['product'],
                                        price=item['price'],
                                        quantity=item['quantity'])
            # Clear the cart after saving the order
            cart.clear()
            return render(request, 'store/order_created.html', {'order': order})
    else:
        form = OrderCreateForm()
    return render(request, 'store/order_checkout.html', {'cart': cart, 'form': form})


@login_required
def customer_dashboard(request):
    orders = request.user.orders.all()
    return render(request, 'store/dashboard.html', {'orders': orders})