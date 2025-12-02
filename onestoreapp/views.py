from datetime import timezone
from django.shortcuts import get_object_or_404, render,redirect
from django.urls import reverse
from .models import *
from django.contrib import messages
from django.db.models import Q
from django.db.models import Sum, Count
from django.template.loader import get_template
from django.http import HttpResponse
from xhtml2pdf import pisa
from django.shortcuts import render
  # Use your actual model



def index(request):
    return render(request,'index.html')

def register(request):
    if request.method == "POST":
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        phone = request.POST.get('phone')  # Optional fields
        address = request.POST.get('address')
        pincode = request.POST['pincode']
        location = request.POST['location']

        # Check if the email is already registered
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")
            return redirect('register')

        # Create a new user (without hashing password)
        User.objects.create(
            username=username,
            email=email,
            password=password,  # This is stored as plain text (not recommended)
            phone=phone,
            address=address,
            pincode=pincode,
            location=location
        )
        messages.success(request, "Registration successful. Please log in.")
        return redirect('login')

    return render(request, 'register.html')

def login(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']

        # Check if it's a regular user
        user = User.objects.filter(email=email, password=password).first()
        admin = Admin.objects.filter(email=email, password=password).first()
        store = Store.objects.filter(email=email,password=password).first()

        if user:
            request.session['user_id'] = user.id
            request.session['role'] = 'user'
            messages.success(request, "Login successful!")
            return redirect('user_index')

        elif admin:
            request.session['admin_id'] = admin.id
            request.session['role'] = 'admin'
            messages.success(request, "Admin login successful!")
            return redirect('admin_index')
        
        elif store:
            request.session['store_id'] = store.id
            request.session['role'] = 'store'
            messages.success(request, "Store Admin login successful!")
            return redirect('store_index')

        else:
            messages.error(request, "Invalid email or password.")
            return redirect('login')

    return render(request, 'login.html')

def logout(request):
    request.session.flush()  # Clear session data
    messages.success(request, "You have been logged out.")
    return redirect('login')

def user_index(request):
    return render(request,'user/user_index.html')

def admin_index(request):
    return render(request,'admin/admin_index.html')
def store_index(request):
    if 'store_id' not in request.session or request.session.get('role') != 'store':
        return redirect('login')
    
    store_id = request.session['store_id']
    unread_count = Notification.objects.filter(store_id=store_id, is_read=False).count()
    
    return render(request, 'store/store_index.html', {
        'unread_count': unread_count,
        # ... other context data ...
    })


def add_categories_page(request):
    categories = Category.objects.all()
    return render(request, 'admin/add_categories.html', {'categories': categories})

def add_category(request):
    if request.method == "POST":
        name = request.POST.get("category_name")
        if name:
            Category.objects.create(name=name)
            messages.success(request, "Category added successfully!")
        else:
            messages.error(request, "Please enter a category name.")
    return redirect('add_categories_page')

def add_subcategory(request):
    if request.method == "POST":
        category_id = request.POST.get("parent_category")
        subcategory_name = request.POST.get("subcategory_name")
        if category_id and subcategory_name:
            try:
                parent_category = Category.objects.get(id=category_id)
                Subcategory.objects.create(category=parent_category, name=subcategory_name)
                messages.success(request, "Subcategory added successfully!")
            except Category.DoesNotExist:
                messages.error(request, "Selected category does not exist.")
        else:
            messages.error(request, "Please fill all fields for subcategory.")
    return redirect('add_categories_page')

def view_categories(request):
    categories = Category.objects.prefetch_related('subcategories').all()
    return render(request, 'admin/add_categories.html', {'categories': categories})


def manage_store(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        pincode = request.POST.get('pincode')
        location = request.POST.get('location')

        Store.objects.create(
            name=name,
            email=email,
            password=password,
            phone=phone,
            address=address,
            pincode=pincode,
            location=location
        )
        messages.success(request, 'Store added successfully!')
        return redirect('manage_store')

    stores = Store.objects.all()
    return render(request, 'admin/store_management.html', {'stores': stores})


# View to edit a store
def edit_store(request, store_id):
    store = Store.objects.get(id=store_id)

    if request.method == 'POST':
        store.name = request.POST.get('name')
        store.email = request.POST.get('email')
        store.password = request.POST.get('password')
        store.phone = request.POST.get('phone')
        store.address = request.POST.get('address')
        store.pincode = request.POST.get('pincode')
        store.location = request.POST.get('location')
        store.save()
        messages.success(request, 'Store updated successfully!')
        return redirect('manage_store')

    return render(request, 'admin/edit_store.html', {'store': store})


# View to delete a store
def delete_store(request, store_id):
    store = Store.objects.get(id=store_id)
    store.delete()
    messages.success(request, 'Store deleted successfully!')
    return redirect('manage_store')

def edit_account(request, user_id):
    user = User.objects.get(id=user_id)

    if request.method == "POST":
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.phone = request.POST.get("phone")
        user.address = request.POST.get("address")
        user.pincode = request.POST.get("pincode")
        user.location = request.POST.get("location")
        user.password = request.POST.get("password")
        user.save()
        messages.success(request, 'User Updated successfully!')
        return redirect('view_profile')  # Redirect after saving

    return render(request, "user/edit_account.html", {'user': user})

def view_profile(request):
    user_id=request.session.get('user_id')
    print(user_id)
    user = User.objects.get(id=user_id)
    return render(request, "user/view_profile.html", {'user': user})

def add_product(request):
    if request.method == 'POST':
        store_id = request.session.get('store_id')  # Assuming session has store ID
        store = Store.objects.get(id=store_id)
        name = request.POST['name']
        price = request.POST['price']
        description = request.POST['description']
        quantity = request.POST['quantity']
        order_preference = request.POST.get('order_preference', 0)
        category_id = request.POST['category']
        subcategory_id = request.POST['subcategory']
        images = request.FILES.getlist('images')

        category = Category.objects.get(id=category_id)
        subcategory = Subcategory.objects.get(id=subcategory_id)

        product = Product.objects.create(
            store=store,
            category=category,
            subcategory=subcategory,
            name=name,
            price=price,
            description=description,
            quantity=quantity,
            order_preference=order_preference
        )

        for img in images:
            ProductImage.objects.create(product=product, image=img)

        messages.success(request, 'Product added successfully!')
        return redirect('add_product')

    categories = Category.objects.all()
    subcategories = Subcategory.objects.all()
    return render(request, 'store/add_product.html', {'categories': categories, 'subcategories': subcategories})
    
    
def store_products(request):
    store_id = request.session.get('store_id')
    if not store_id:
        return redirect('store_login')  # redirect if store not logged in

    products = Product.objects.filter(store_id=store_id).order_by('-created_at')
    return render(request, 'store/view_products.html', {'products': products})

def edit_product(request):
    if request.method == "POST":
        product_id = request.POST.get('product_id')
        product = get_object_or_404(Product, id=product_id)

        # Update product details
        product.price = request.POST.get('price')
        product.quantity = request.POST.get('quantity')
        product.order_preference = request.POST.get('order_preference')
        product.save()
        messages.success(request, 'Product Updated successfully.')
        return redirect('store_products')  # Redirect after saving

    # Handle GET request (fetch product by ID from GET parameters)
    product_id = request.GET.get('id')  # Get the ID from the URL
    if product_id:  
        product = get_object_or_404(Product, id=product_id)
        return render(request, 'store/edit_product.html', {'product': product})

    return redirect('store_products')

def explore_products(request):
    # Initial queryset with necessary related fields for efficiency
    products = Product.objects.select_related('category', 'subcategory', 'store').prefetch_related('images').all()

    # --- Filters ---
    category_id = request.GET.get('category')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    search_query = request.GET.get('search')

    if category_id:
        products = products.filter(category_id=category_id)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if search_query:
        # Search by name, and optionally description/store name
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(store__name__icontains=search_query)
        )

    # --- Sorting ---
    sort_by = request.GET.get('sort')
    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'preference':
        products = products.order_by('-order_preference')
    else:
        products = products.order_by('-created_at')  # Default sorting

    # All categories for dropdown
    categories = Category.objects.all()

    context = {
        'products': products,
        'categories': categories,
    }
    return render(request, 'user/explore_products.html', context)

# def add_to_cart(request):
#     user_id = request.session.get('user_id')  # Get user ID from session
#     if not user_id:
#         return redirect('login')

#     if request.method == "POST":
#         product_id = request.POST.get('product_id')
#         quantity = int(request.POST.get('qnty', 1))
#         product = get_object_or_404(Product, id=product_id)

#         if quantity > product.stock:
#             messages.error(request, 'Quantity exceeds available stock.')
#             return redirect(f'{reverse("details")}?id={product_id}')
        
#         total_price = product.price * quantity

#         cart_item = Cart.objects.filter(user_id=user_id, product=product).first()
        
#         if cart_item:
#             cart_item.quantity += quantity
#             cart_item.total_price = cart_item.quantity * product.price
#             cart_item.save()
#         else:
#             Cart.objects.create(
#                 user_id=user_id,
#                 product_id=product_id,
#                 quantity=quantity,
#                 total_price=total_price,
#             )

#         messages.success(request, 'Product added to cart successfully.')
#         return redirect('explore_products')
    

def add_to_cart(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    if request.method == "POST":
        product_id = request.POST.get('product_id')

        if not product_id:
            messages.error(request, "Product ID not found.")
            return redirect('explore_products')

        try:
            product = get_object_or_404(Product, id=product_id)
        except:
            messages.error(request, "Product not found.")
            return redirect('explore_products')

        quantity = int(request.POST.get('qnty', 1))

        if quantity > product.quantity:
            messages.error(request, 'Quantity exceeds available stock.')
            return redirect(f'{reverse("details")}?id={product_id}')
        
        total_price = product.price * quantity

        cart_item = Cart.objects.filter(user_id=user_id, product=product).first()

        if cart_item:
            cart_item.quantity += quantity
            cart_item.total_price = cart_item.quantity * product.price
            cart_item.save()
        else:
            Cart.objects.create(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity,
                total_price=total_price,
            )

        messages.success(request, 'Product added to cart successfully.')
        return redirect('view_cart')
    
    
def view_cart(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    cart_items = Cart.objects.filter(user_id=user_id)
    total_amount = sum(item.total_price for item in cart_items)

    return render(request, 'user/cart.html', {
        'cart_items': cart_items,
        'total_amount': total_amount
    })
    
def update_cart_quantity(request):
    if request.method == "POST":
        user_id = request.session.get('user_id')
        cart_id = request.POST.get('cart_id')
        action = request.POST.get('action')  # increase or decrease
        quantity = int(request.POST.get('quantity'))

        cart_item = Cart.objects.filter(id=cart_id, user_id=user_id).first()

        if cart_item:
            if action == "increase":
                if cart_item.quantity + 1 <= cart_item.product.quantity:
                    cart_item.quantity += 1
                else:
                    messages.error(request, 'Cannot exceed available stock.')
            elif action == "decrease":
                if cart_item.quantity > 1:
                    cart_item.quantity -= 1
                else:
                    cart_item.delete()
                    messages.success(request, 'Item removed from cart.')
                    return redirect('view_cart')
            else:
                # Manual update (from input field if needed)
                if quantity > cart_item.product.quantity:
                    messages.error(request, 'Quantity exceeds available stock.')
                elif quantity <= 0:
                    cart_item.delete()
                    messages.success(request, 'Item removed from cart.')
                    return redirect('view_cart')
                else:
                    cart_item.quantity = quantity

            cart_item.total_price = cart_item.quantity * cart_item.product.price
            cart_item.save()
            messages.success(request, 'Cart updated.')

        return redirect('view_cart')

def add_to_wishlist(request):
    user_id = request.session.get('user_id')  # Or use request.user if using Django auth
    if not user_id:
        return redirect('login')

    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        if not product_id:
            messages.error(request, "Product ID is missing.")
            return redirect('explore_products')

        product = get_object_or_404(Product, id=product_id)

        # Check if already in wishlist
        existing = Wishlist.objects.filter(user_id=user_id, product=product).first()
        if existing:
            messages.info(request, 'Product already in your wishlist.')
        else:
            Wishlist.objects.create(user_id=user_id, product=product)
            messages.success(request, 'Product added to wishlist.')

        return redirect('view_wishlist')
    
def view_wishlist(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    wishlist_items = Wishlist.objects.filter(user_id=user_id).select_related('product')

    context = {
        'wishlist_items': wishlist_items
    }
    return render(request, 'user/wishlist.html', context)


# def place_order(request):
#     user_id = request.session.get('user_id')
#     if not user_id:
#         messages.error(request, "User not logged in.")
#         return redirect('login')

#     user = get_object_or_404(User, id=user_id)
#     cart_items = Cart.objects.filter(user=user)

#     if not cart_items.exists():
#         messages.error(request, "Your cart is empty.")
#         return redirect('cart_view')

#     order_ids = []
#     for item in cart_items:
#         order = Order.objects.create(
#             user=user,
#             product=item.product,
#             cart=item,
#             total_amount=item.product.price * item.quantity,
#         )
#         order_ids.append(order.id)

#     # Save order IDs to session
#     request.session['order_ids'] = order_ids

#     return render(request, 'user/payment.html', {'orders': Order.objects.filter(id__in=order_ids)})





def payment_page(request):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please login to proceed to payment.")
        return redirect('login')

    order_ids = request.session.get('order_ids', [])
    if not order_ids:
        messages.error(request, "No orders found. Please create an order first.")
        return redirect('view_cart')

    orders = Order.objects.filter(id__in=order_ids, user_id=user_id)
    if not orders.exists():
        messages.error(request, "Your session expired. Please create a new order.")
        return redirect('view_cart')

    total_amount = sum(order.total_amount for order in orders)
    
    return render(request, 'user/payment.html', {
        'orders': orders,
        'total_amount': total_amount
    })


# def process_payment(request):
#     if request.method == 'POST':
#         order_id = request.POST.get('order_id')
#         method = request.POST.get('method')

#         try:
#             order = Order.objects.get(id=order_id)
#         except Order.DoesNotExist:
#             messages.error(request, "Order not found.")
#             return redirect('view_cart')

#         # Create payment entry
#         payment = Payment(order=order, method=method)

#         if method == 'UPI':
#             payment.upi_id = request.POST.get('upi_id')
#         elif method == 'Card':
#             payment.cardholder_name = request.POST.get('cardholder_name')
#             payment.card_number = request.POST.get('card_number')
#             payment.card_expiry = request.POST.get('card_expiry')
#             payment.card_cvv = request.POST.get('card_cvv')

#         payment.is_paid = True
#         payment.save()

#         # ✅ Set status to 'Pending'
#         order.status = 'Pending'
#         order.save()

#         # ✅ Remove the cart item linked to this order
#         if order.cart:
#             order.cart.delete()

#         messages.success(request, 'Payment successful! Your order is now pending.')
#         return redirect('view_cart')

#     return redirect('payment_page')



# new
from django.db import transaction

from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Order, Payment, Cart, Product

def place_order(request):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please login to complete your order.")
        return redirect('login')

    try:
        with transaction.atomic():
            cart_items = Cart.objects.filter(user_id=user_id).select_related('product')
            
            if not cart_items.exists():
                messages.error(request, "Your cart is empty.")
                return redirect('view_cart')

            # Verify stock availability before creating orders
            for item in cart_items:
                if item.quantity > item.product.quantity:
                    messages.error(request, f"Not enough stock for {item.product.name}. Available: {item.product.quantity}")
                    return redirect('view_cart')

            # Create orders
            order_ids = []
            for item in cart_items:
                order = Order.objects.create(
                    user_id=user_id,
                    product=item.product,
                    quantity=item.quantity,
                    total_amount=item.total_price,
                )
                order_ids.append(order.id)

            # Store order IDs in session
            request.session['order_ids'] = order_ids
            request.session.modified = True

            return redirect('payment_page')

    except Exception as e:
        messages.error(request, f"Order failed: {str(e)}")
        return redirect('view_cart')

def process_payment(request):
    if request.method != 'POST':
        return redirect('payment_page')

    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please login to complete payment.")
        return redirect('login')

    order_ids = request.session.get('order_ids', [])
    if not order_ids:
        messages.error(request, "No orders found in your session.")
        return redirect('view_cart')

    try:
        with transaction.atomic():
            # Get all orders at once
            orders = Order.objects.filter(id__in=order_ids, user_id=user_id)
            if not orders.exists():
                raise Exception("No valid orders found")

            # Process each order
            for order in orders:
                # Get the product
                product = order.product
                
                # Verify stock again (in case it changed since order creation)
                if order.quantity > product.quantity:
                    raise Exception(f"Not enough stock for {product.name}. Available: {product.quantity}")
                
                # Update product quantity
                product.quantity -= order.quantity
                product.save()

                # Create payment record
                payment_data = {
                    'order': order,
                    'method': request.POST.get('method'),
                    'is_paid': True,
                }

                # Add payment method specific fields
                if request.POST.get('method') == 'UPI':
                    payment_data['upi_id'] = request.POST.get('upi_id')
                elif request.POST.get('method') == 'Card':
                    payment_data.update({
                        'cardholder_name': request.POST.get('cardholder_name'),
                        'card_number': request.POST.get('card_number'),
                        'card_expiry': request.POST.get('card_expiry'),
                        'card_cvv': request.POST.get('card_cvv'),
                    })

                Payment.objects.create(**payment_data)

                # Update order status
                order.status = 'Pending'
                order.save()

            # Clear the user's cart
            Cart.objects.filter(user_id=user_id).delete()

            # Clear session data
            request.session.pop('order_ids', None)
            request.session.modified = True

            messages.success(request, "Payment successful! Your order is being processed.")
            return redirect('explore_products')

    except Exception as e:
        messages.error(request, f"Payment failed: {str(e)}")
        return redirect('payment_page')
    
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from .models import Wishlist

def remove_from_wishlist(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        if not user_id:
            messages.error(request, "Please login to manage your wishlist.")
            return redirect('login')
        
        product_id = request.POST.get('product_id')
        if not product_id:
            messages.error(request, "Product not specified.")
            return redirect('view_wishlist')
        
        try:
            # Get the wishlist item for this user and product
            wishlist_item = Wishlist.objects.get(
                user_id=user_id,
                product_id=product_id
            )
            wishlist_item.delete()
            messages.success(request, "Item removed from your wishlist.")
        except Wishlist.DoesNotExist:
            messages.error(request, "Item not found in your wishlist.")
        except Exception as e:
            messages.error(request, f"Error removing item: {str(e)}")
        
        return redirect('view_wishlist')
    
    return redirect('view_wishlist')

def order_history(request):
    user_id= request.session.get('user_id')
    orders = Order.objects.filter(user_id=user_id).select_related('product').order_by('-created_at')
    
    # Calculate total spent (optional)
    total_spent = sum(order.total_amount for order in orders)
    
    context = {
        'orders': orders,
        'total_spent': total_spent,
    }
    return render(request, 'user/order_history.html', context)




from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from .models import Order, Notification

from django.db import transaction
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from .models import Order, Notification

def cancel_order(request, order_id):
    if 'user_id' not in request.session:
        messages.error(request, "Please login to cancel orders")
        return redirect('login')

    try:
        with transaction.atomic():
            order = get_object_or_404(Order, id=order_id, user_id=request.session['user_id'])

            if request.method == 'POST':
                if order.status == 'Pending':
                    # Cancel the order
                    order.status = 'Cancelled'
                    order.save()

                    # Restore product stock
                    product = order.product
                    product.quantity += order.quantity
                    product.save()

                    # Notify store
                    Notification.objects.create(
                        store=product.store,
                        order=order,
                        message=f"Order #{order.id} for {product.name} has been cancelled by the user"
                    )

                    # Add multiple messages
                    messages.success(request, f"Your order #{order.id} has been cancelled.")
                    messages.info(request, "The payment amount will be refunded to your original payment method.")
                else:
                    messages.error(request, "Only pending orders can be cancelled.")
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")

    return redirect('order_history')



def order_history(request):
    # Check if user is logged in through session
    if 'user_id' not in request.session or request.session.get('role') != 'user':
        messages.error(request, "Please login to view your orders")
        return redirect('login')
    
    user_id = request.session['user_id']
    orders = Order.objects.filter(user_id=user_id).select_related('product').order_by('-created_at')
    return render(request, 'user/order_history.html', {'orders': orders})



def seller_notifications(request):
    # Check if store is logged in through session
    if 'store_id' not in request.session or request.session.get('role') != 'store':
        messages.error(request, "Please login as a store to view notifications")
        return redirect('login')
    
    store_id = request.session['store_id']
    notifications = Notification.objects.filter(store_id=store_id).select_related('order')
    
    # Mark as read when viewed
    Notification.objects.filter(store_id=store_id, is_read=False).update(is_read=True)
    
    return render(request, 'store/notifications.html', {
        'notifications': notifications,
        'unread_count': 0  # Will be zero since we just marked all as read
    })
    
    
    
    
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Order, Notification

def store_order_detail(request, order_id):
    if 'store_id' not in request.session:
        messages.error(request, "You must be logged in as a store to view order details.")
        return redirect('store_login')  # adjust as per your login URL

    # Get the order that belongs to this store
    order = get_object_or_404(Order, id=order_id, product__store_id=request.session['store_id'])

    # Mark related notifications as read
    Notification.objects.filter(order=order, store_id=request.session['store_id'], is_read=False).update(is_read=True)

    context = {
        'order': order,
    }
    return render(request, 'store/store_order_detail.html', context)


def store_orders(request):
    if 'store_id' not in request.session:
        return redirect('store_login')

    store_id = request.session['store_id']
    pending_orders = Order.objects.filter(product__store_id=store_id, status='Pending').order_by('-created_at')

    return render(request, 'store/store_orders.html', {'orders': pending_orders})


def confirm_order(request, order_id):
    if 'store_id' not in request.session:
        messages.error(request, "Login required")
        return redirect('login')

    try:
        with transaction.atomic():
            order = get_object_or_404(Order, id=order_id, product__store_id=request.session['store_id'])
            if order.status == 'Pending':
                order.status = 'Completed'
                order.save()
                messages.success(request, f"Order #{order.id} marked as Completed.")
            else:
                messages.warning(request, "Only pending orders can be confirmed.")
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")

    return redirect('store_orders')


def store_completed_orders(request):
    if 'store_id' not in request.session:
        return redirect('store_login')

    store_id = request.session['store_id']
    orders = Order.objects.filter(product__store_id=store_id, status='Completed').order_by('-updated_at')
    return render(request, 'store/completed_orders.html', {'orders': orders})


def edit_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.save()
        messages.success(request, 'Category updated successfully.')
        return redirect('view_categories')
    return render(request, 'admin/edit_category.html', {'category': category})

def delete_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    category.delete()
    messages.success(request, 'Category deleted successfully.')
    return redirect('view_categories')

def edit_subcategory(request, subcategory_id):
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    if request.method == 'POST':
        subcategory.name = request.POST.get('name')
        subcategory.save()
        messages.success(request, 'Subcategory updated successfully.')
        return redirect('view_categories')
    return render(request, 'admin/edit_subcategory.html', {'subcategory': subcategory})

def delete_subcategory(request, subcategory_id):
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    subcategory.delete()
    messages.success(request, 'Subcategory deleted successfully.')
    return redirect('view_categories')

def view_stores_by_location(request):
    location = request.GET.get('location')
    stores = Store.objects.all()

    if location:
        stores = stores.filter(location__icontains=location)

    context = {
        'stores': stores,
        'selected_location': location,
    }
    return render(request, 'user/view_stores.html', context)

def view_store_products(request, store_id):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please login first.")
        return redirect('login')

    try:
        store = Store.objects.get(id=store_id)
    except Store.DoesNotExist:
        messages.error(request, "Store not found.")
        return redirect('store_list')  # Or your main store listing view

    products = Product.objects.filter(store=store).order_by('order_preference')

    return render(request, 'user/store_products.html', {'store': store, 'products': products})



def admin_view_store_products(request, store_id):
    store = get_object_or_404(Store, id=store_id)
    products = Product.objects.filter(store=store).order_by('order_preference')

    return render(request, 'admin/admin_store_products.html', {
        'store': store,
        'products': products
    })


def admin_explore_products(request):
    # Initial queryset with necessary related fields for efficiency
    products = Product.objects.select_related('category', 'subcategory', 'store').prefetch_related('images').all()

    # --- Filters ---
    category_id = request.GET.get('category')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    search_query = request.GET.get('search')

    if category_id:
        products = products.filter(category_id=category_id)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if search_query:
        # Search by name, and optionally description/store name
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(store__name__icontains=search_query)
        )

    # --- Sorting ---
    sort_by = request.GET.get('sort')
    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'preference':
        products = products.order_by('-order_preference')
    else:
        products = products.order_by('-created_at')  # Default sorting

    # All categories for dropdown
    categories = Category.objects.all()

    context = {
        'products': products,
        'categories': categories,
    }
    return render(request, 'admin/admin_explore_products.html', context)


def add_review(request, product_id):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please login to leave a review.")
        return redirect('login')

    product = get_object_or_404(Product, id=product_id)

    if request.method == 'POST':
        rating = request.POST.get('rating')
        review = request.POST.get('review')

        if not (rating and review):
            messages.error(request, "All fields are required.")
            return redirect('add_review', product_id=product_id)

        ReviewRating.objects.update_or_create(
            user_id=user_id,
            product=product,
            defaults={
                'rating': rating,
                'review': review
            }
        )

        messages.success(request, "Review submitted successfully.")
        return redirect('order_history')

    return render(request, 'user/review_rating.html', {'product': product})

from django.db.models import Avg, Count 

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = ReviewRating.objects.filter(product=product)

    average_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
    if average_rating is None:
        average_rating = 0

    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': round(average_rating, 1),
    }
    return render(request, 'user/product_detail.html', context)

def give_feedback(request):
    if request.method == "POST":
        user_id = request.session.get('user_id')  # Fetch user ID from session
        rating = request.POST.get('rating')
        feedback_text = request.POST.get('feedback')

        if user_id:
            try:
                user = User.objects.get(id=user_id)
                Feedback.objects.create(
                    user=user,
                    rating=rating,
                    feedback=feedback_text
                )
                messages.success(request, "Thank you for your feedback!")
                return redirect('give_feedback')
            except User.DoesNotExist:
                messages.error(request, "Invalid user.")
        else:
            messages.error(request, "User session not found. Please log in.")

    return render(request, 'user/give_feedback.html')

def view_feedbacks(request):
    feedbacks = Feedback.objects.all().order_by('-created_at')  # Most recent first
    return render(request, 'admin/view_feedbacks.html', {'feedbacks': feedbacks})

def admin_product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = ReviewRating.objects.filter(product=product)

    average_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
    if average_rating is None:
        average_rating = 0

    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': round(average_rating, 1),
    }
    return render(request, 'admin/admin_product_detail.html', context)

def store_product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = ReviewRating.objects.filter(product=product)

    average_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
    if average_rating is None:
        average_rating = 0

    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': round(average_rating, 1),
    }
    return render(request, 'store/store_product_detail.html', context)

def admin_view_orders(request):
    orders = Order.objects.select_related('user', 'product').order_by('-created_at')
    return render(request, 'admin/admin_view_orders.html', {'orders': orders})

def report_dashboard(request):
    completed_orders = Order.objects.filter(status='Completed')
    pending_orders = Order.objects.filter(status='Pending')

    shop_new_orders = (
        Order.objects.filter(status='Pending')
        .values('product__store__name')
        .annotate(total_orders=Count('id'), total_amount=Sum('total_amount'))
    )

    shop_completed_orders = (
        Order.objects.filter(status='Completed')
        .values('product__store__name')
        .annotate(total_orders=Count('id'), total_amount=Sum('total_amount'))
    )

    context = {
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'shop_new_orders': shop_new_orders,
        'shop_completed_orders': shop_completed_orders,
    }

    return render(request, 'admin/order_reports.html', context)

def delete_product(request, product_id):
    product = get_object_or_404(Product,id=product_id)
    product.delete()
    messages.success(request, 'Product deleted successfully.')
    return redirect('store_products')


def download_order_report_pdf(request):
    completed_orders = Order.objects.filter(status='Completed')
    pending_orders = Order.objects.filter(status='Pending')

    shop_new_orders = Order.objects.filter(status='Pending').values(
        'product__store__name'
    ).annotate(
        total_orders=Count('id'),
        total_amount=Sum('total_amount')
    )

    shop_completed_orders = Order.objects.filter(status='Completed').values(
        'product__store__name'
    ).annotate(
        total_orders=Count('id'),
        total_amount=Sum('total_amount')
    )

    template_path = 'admin/order_reports.html'
    context = {
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'shop_new_orders': shop_new_orders,
        'shop_completed_orders': shop_completed_orders,
        'is_pdf': True,  # This tells the template we're rendering for PDF
    }

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="order_report.pdf"'

    template = get_template(template_path)
    html = template.render(context)

    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response
