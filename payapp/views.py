from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
import stripe, uuid, json
from django.conf import settings

from django.http import JsonResponse
from .models import category, product,Order, Orderitem, Customerdetail


stripe.api_key = settings.STRIPE_SECRET_KEY


# Create your views here.
############################ store dashboard ###########################################
def store_dashboard(request):
    category_id = request.GET.get('category')
    categories = category.objects.all()

    if category_id:
        products = product.objects.filter(category_id=category_id)
    else:
        products = product.objects.all()

    return render(request, "store/dashboard.html", {
        "categories": categories,
        "products": products
    })


################################## add to cart ######################

# ---------------- Add to Cart ----------------#

class Cart(LoginRequiredMixin, View):
    # ...existing code...
    def post(self,request, *args, **kwargs):
        product_id = str(kwargs.get('product_id'))
        cart = self.request.session.get("cart",{})
        quantity = int(request.POST.get('quantity', 1))

        if product_id in cart:
            cart[product_id] += quantity
        else:
            cart[product_id] = quantity
        request.session['cart'] = cart
        messages.success(request,'added to your Cart!!')
        category_id = request.POST.get('category_id')
        if category_id:
            return redirect(f"/home/?category_id={category_id}") 
        return redirect('store_dashboard')

# ---------------- Cart ----------------

class Cartview(LoginRequiredMixin,TemplateView):
    stripe.api_key = settings.STRIPE_SECRET_KEY
    template_name='mycart.html'
    def get(self, request, *args, **kwargs):
        context=super().get_context_data(**kwargs)
        cart=self.request.session.get('cart',{})
        productlist=[]
        grand_total=0
        cart_count = sum(cart.values())
        for product_id , qty in cart.items():
            productid=product.objects.get(id=product_id)
            totalprice=productid.price*qty
            grand_total += totalprice
            productlist.append({
                'product':productid,
                'quantity':qty,
                'totalprice':totalprice,

            })
        form=Order()
        return render(request, 'store/mycart.html', {'cart_items': productlist, 'cart_total': grand_total,'cart_count':cart_count,'order':form,"STRIPE_PUBLISHABLE_KEY": settings.STRIPE_PUBLISHABLE_KEY,})


# ---------------- Remove from Cart ----------------
def remove_from_cart(request, product_id):
    cart = request.session.get("cart", {})
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session["cart"] = cart
        request.session.modified = True
    return redirect("mycart")

from django.core.mail import send_mail

def send_order_notification(order):
    subject = f"New Order #{order.id} Paid"
    message = (
        f"Hello ahsan,\n\n"
        f"Order #{order.id} has been paid successfully.\n"
        f"Customer: {order.customer.customer_name}\n"
        f"Total: ${order.grand_total}\n"
        f'order items:${order.o}\n'
        f"Check your admin panel for details."
    )
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [settings.ADMIN_EMAIL],  # your email here
        fail_silently=False,
    )
class Checkout(LoginRequiredMixin, View):
    def get(self, request):
        cart = self.request.session.get('cart', {})
        productlist = []
        grand_total = 0

        for prod_id, qty in cart.items():
            prod = product.objects.get(id=prod_id)
            total = prod.price * qty
            productlist.append({'product': prod, 'quantity': qty, 'totalprice': total})
            grand_total += total

        return render(request, "store/checkout.html", {
            "cart_items": productlist,
            "cart_total": grand_total,
            "STRIPE_PUBLISHABLE_KEY": settings.STRIPE_PUBLISHABLE_KEY,
        })

    def post(self, request):
        # 1️⃣ Handle Stripe AJAX request (card payment initialization)
        if request.content_type == "application/json":
            try:
                data = json.loads(request.body)
                amount = int(float(data.get("amount", 0)) * 100)

                intent = stripe.PaymentIntent.create(
                    amount=amount,
                    currency="usd",
                    automatic_payment_methods={"enabled": True},
                )
                return JsonResponse({"clientSecret": intent["client_secret"]})
            except Exception as e:
                return JsonResponse({"error": str(e)}, status=400)

        # 2️⃣ Handle COD or CARD form submit
        cart = self.request.session.get('cart', {})
        if not cart:
            messages.info(request, "Cart is Empty!!")
            return redirect("mycart")

        contact_no = request.POST.get('contact')
        email = request.POST.get('email')
        address = request.POST.get('address')
        payment_method = request.POST.get("payment_method")

        # Save customer details
        detail = Customerdetail.objects.create(
            customer_name=request.user.username,
            customer_address=address,
            customer_email=email,
            customer_number=contact_no,
        )

        # Create order
        order = Order.objects.create(customer=detail, grand_total=0)
        grand_total = 0

        for prod_id, qty in cart.items():
            prod = product.objects.get(id=prod_id)
            total = prod.price * int(qty)
            Orderitem.objects.create(
                order=order,
                product=prod,
                quantity=qty,
                price=prod.price,
                total=total,
                image=prod.image.name,
            )
            grand_total += total

        # ✅ Cash on Delivery
        if payment_method == "cod":
            order.grand_total = grand_total
            order.payment_method = "COD"
            order.save()
            request.session['cart'] = {}
            messages.success(request, "💵 Cash on Delivery order placed!")
            return redirect("mycart")

        # ✅ Card Payment (Stripe)
        elif payment_method == "card":
            try:
                intent = stripe.PaymentIntent.create(
                    amount=int(grand_total * 100),  # cents
                    currency="usd",
                    automatic_payment_methods={"enabled": True},
                )
                order.grand_total = grand_total
                order.payment_method = "CARD"
                order.stripe_payment_id = intent.id
                order.save()
                send_order_notification(order)
                request.session['cart'] = {}
                messages.success(request, "💳 Card payment started!")
                return JsonResponse({"clientSecret": intent["client_secret"]})

            except Exception as e:
                messages.error(request, f"Stripe error: {str(e)}")
                return redirect("checkout")

        return redirect("mycart")

########################### authentication ###########################################

def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        try:
            user = User.objects.get(email=email)
            user = authenticate(request, username=user.username, password=password)
            if user:
                login(request, user)
                return redirect("dashboard") 
            else:
                messages.error(request, "Invalid credentials")
        except User.DoesNotExist:
            messages.error(request, "No user with this email")
    return render(request, "auth/login.html")

def signup_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 != password2:
            messages.error(request, "Passwords do not match")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
        else:
            user = User.objects.create_user(username=username, email=email, password=password1)
            login(request, user)
            return redirect("dashboard")
    return render(request, "auth/signup.html")

def logout_view(request):
    logout(request)
    return redirect("admin_login")


######################################## admin panel #################################
def admin_base(request):
    return render(request, 'admin/admin_base.html')
######################################## admin  dashboard#################################

def dashboard(request):
    return render(request, 'admin/dashboard.html')
######################################## admin  product #################################
def products(request):
    products_list = product.objects.all()
    return render(request, 'admin/products.html', {'products': products_list})

######################################## admin edit product #################################
def edit_product(request, product_id):
    prod = get_object_or_404(product, id=product_id)
    categories_list = category.objects.all()
    if request.method == "POST":
        prod.name = request.POST.get("name")
        prod.price = request.POST.get("price")
        prod.description = request.POST.get("description", "")
        category_id = request.POST.get("category")
        image = request.FILES.get("image")
        if category_id:
            try:
                prod.category = category.objects.get(id=category_id)
            except category.DoesNotExist:
                messages.error(request, "Selected category does not exist.")
                return render(request, "admin/edit_product.html", {"prod": prod, "categories": categories_list})
        if image:
            prod.image = image
        prod.save()
        messages.success(request, "Product updated successfully!")
        return redirect("products")
    return render(request, "admin/add_product.html", {"prod": prod, "categories": categories_list})
######################################## admin add product #################################


def add_product(request):
    categories_list = category.objects.all()
    if request.method == "POST":
        name = request.POST.get("name")
        price = request.POST.get("price")
        description = request.POST.get("description", "")
        category_id = request.POST.get("category")
        image = request.FILES.get("image")

        if not name or not price or not category_id:
            messages.error(request, "Please fill all required fields.")
        else:
            try:
                cat = category.objects.get(id=category_id)
                product.objects.create(
                    name=name,
                    price=price,
                    description=description,
                    category=cat,
                    image=image
                )
                messages.success(request, "Product added successfully!")
                return redirect("products")
            except category.DoesNotExist:
                messages.error(request, "Selected category does not exist.")
    return render(request, "admin/add_product.html", {"categories": categories_list})

######################################## admin delete product #################################
def delete_product(request, product_id):
    prod = get_object_or_404(product, id=product_id)
    prod.delete()
    messages.success(request, "Product deleted successfully!")
    return redirect("products")
######################################## admin orders #################################

def orders(request):
    all_orders = Order.objects.select_related("customer").all().order_by("-id")
    return render(request, "admin/orders.html", {"orders": all_orders})
######################################## admin order history  #################################

def order_history(request):
    return render(request, 'admin/order_history.html')
######################################## admin categories  #################################

def categories(request):
    if request.method == "POST":
        cat_name = request.POST.get("category")
        if cat_name:
            if not category.objects.filter(category=cat_name).exists():
                category.objects.create(category=cat_name)
            else:
                messages.error(request, "Category already exists.")
    categories_list = category.objects.all()
    return render(request, 'admin/categories.html', {'categories': categories_list})
