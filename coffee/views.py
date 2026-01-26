from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.templatetags.static import static
from django.db.models import Sum

from .models import Product, Order, OrderItem, Review, Profile
from .forms import RegisterForm, ReviewForm

import random

# ---------------------------
# Вспомогательные функции
# ---------------------------
def _product_image_url(product):
    img = getattr(product, 'image', '')
    if not img:
        return static('images/default_product.png')
    try:
        return img.url
    except:
        if isinstance(img, str):
            if img.startswith('/'):
                return img
            return static(img)
        return static('images/default_product.png')


# ---------------------------
# Главная
# ---------------------------
def index(request):
    products = list(Product.objects.all())
    recommended = random.sample(products, k=min(1, len(products))) if products else []
    for p in recommended:
        p.image_url = _product_image_url(p)
    return render(request, 'index.html', {'recommended': recommended})


# ---------------------------
# Меню
# ---------------------------
def menu(request):
    products = Product.objects.all()
    purchased_ids = []
    if request.user.is_authenticated:
        purchased_ids = list(
            OrderItem.objects.filter(order__user=request.user).values_list('product_id', flat=True)
        )

    for p in products:
        p.image_url = _product_image_url(p)
        p.average_rating_val = p.average_rating()
        p.reviews_count_val = p.reviews_count()

    return render(request, 'menu.html', {
        'products': products,
        'purchased_ids': purchased_ids
    })


# ---------------------------
# Детальная страница продукта
# ---------------------------
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    product.image_url = _product_image_url(product)
    product.average_rating_val = product.average_rating()
    product.reviews_count_val = product.reviews_count()

    purchased_ids = []
    if request.user.is_authenticated:
        purchased_ids = list(
            OrderItem.objects.filter(order__user=request.user).values_list('product_id', flat=True)
        )

    form = ReviewForm(request.POST or None)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, "Войдите чтобы оставить отзыв.")
            return redirect('login')

        if form.is_valid():
            if product.id in purchased_ids:
                review = form.save(commit=False)
                review.user = request.user
                review.product = product
                review.save()
                messages.success(request, "Спасибо! Ваш отзыв добавлен.")
                return redirect('product_detail', slug=slug)
            else:
                messages.error(request, "Чтобы оставить отзыв — сначала купите этот товар.")
        else:
            messages.error(request, "Исправьте ошибки формы.")

    return render(request, 'product_detail.html', {
        'product': product,
        'form': form,
        'purchased_ids': purchased_ids,
    })


# ---------------------------
# Добавление отзыва (оптимизировано)
# ---------------------------
@login_required
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug)
    purchased = OrderItem.objects.filter(order__user=request.user, product=product).exists()

    if not purchased:
        messages.error(request, "Вы можете оставить отзыв только после покупки.")
        return redirect('product_detail', slug=slug)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            rev = form.save(commit=False)
            rev.user = request.user
            rev.product = product
            rev.save()
            messages.success(request, "Отзыв добавлен!")
        else:
            messages.error(request, "Проверьте данные.")
    return redirect('product_detail', slug=slug)


# ---------------------------
# Логин/Регистрация/Выход
# ---------------------------
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Регистрация прошла успешно! Теперь войдите.")
            return redirect('login')
        else:
            messages.error(request, "Проверьте данные.")
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            auth_login(request, form.get_user())
            return redirect('index')
        else:
            messages.error(request, "Неверный логин или пароль.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    return redirect('index')


# ---------------------------
# Контакты, игра
# ---------------------------
def contacts(request):
    return render(request, 'contacts.html')


def game(request):
    return render(request, 'game.html')


# ---------------------------
# О нас с отзывами о кофейне
# ---------------------------
@login_required
def about_view(request):
    user_orders = Order.objects.filter(user=request.user)
    can_review = user_orders.exists()

    form = ReviewForm(request.POST or None)
    if request.method == 'POST':
        if not can_review:
            messages.error(request, "Чтобы оставить отзыв, нужно сделать хотя бы один заказ.")
            return redirect('about')

        if form.is_valid():
            rev = form.save(commit=False)
            rev.user = request.user
            rev.product = None  # отзыв про кофейню
            rev.save()
            messages.success(request, "Спасибо! Ваш отзыв о кофейне отправлен.")
            return redirect('about')
        else:
            messages.error(request, "Проверьте форму.")

    cafe_reviews = Review.objects.filter(product__isnull=True).order_by('-created_at')

    return render(request, 'about.html', {
        'form': form,
        'can_review': can_review,
        'cafe_reviews': cafe_reviews,
    })


# ---------------------------
# Корзина
# ---------------------------
@login_required
def cart_view(request):
    cart = request.session.get('cart', {})
    items = []
    total = 0

    purchased_ids = list(
        OrderItem.objects.filter(order__user=request.user).values_list('product_id', flat=True)
    )

    for slug, qty in cart.items():
        product = Product.objects.filter(slug=slug).first()
        if not product:
            continue

        line_total = product.price * qty
        total += line_total

        items.append({
            'slug': product.slug,
            'name': product.name,
            'price': product.price,
            'qty': qty,
            'line_total': line_total,
            'image_url': _product_image_url(product),
            'purchased': product.id in purchased_ids,
        })

    profile = getattr(request.user, 'profile', None)
    discount = 0
    if profile:
        total_spent = Order.objects.filter(user=request.user).aggregate(Sum('total'))['total__sum'] or 0
        discount = min((total_spent // 1000) * 5, 30)

    total_after_discount = total * (1 - discount / 100)

    return render(request, 'cart.html', {
        'items': items,
        'total': total_after_discount,
        'discount': discount,
    })


def cart_add(request, slug):
    cart = request.session.get('cart', {})
    cart[slug] = cart.get(slug, 0) + 1
    request.session['cart'] = cart
    return redirect('menu')


def cart_remove(request, slug):
    cart = request.session.get('cart', {})
    if slug in cart:
        del cart[slug]
        request.session['cart'] = cart
    return redirect('cart')


# ---------------------------
# Checkout
# ---------------------------
@login_required
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.info(request, "Ваша корзина пуста.")
        return redirect('cart')

    order = Order.objects.create(user=request.user)
    total = 0

    for slug, qty in cart.items():
        product = get_object_or_404(Product, slug=slug)
        OrderItem.objects.create(order=order, product=product, qty=qty, price=product.price)
        total += product.price * qty

    order.total = total
    order.earned_points = total
    order.save()

    profile = getattr(request.user, 'profile', None)
    if profile:
        profile.points += total
        profile.update_tier()  # убедись, что update_tier() сохраняет профиль

    request.session['cart'] = {}
    messages.success(request, "Заказ оформлен! Баллы начислены.")
    return redirect('profile')


# ---------------------------
# Личный кабинет
# ---------------------------
@login_required
def profile_view(request):
    user = request.user
    profile = user.profile
    orders = Order.objects.filter(user=user).order_by('-id')

    total_spent = 0
    for order in orders:
        order_calc = 0
        for item in order.items.all():
            if item.product:
                item.image_url = _product_image_url(item.product)
                item.name = item.product.name
            else:
                item.image_url = static('images/default_product.png')
                item.name = "Товар"

            item.line_total = item.price * item.qty
            order_calc += item.line_total

        order.total = order_calc if order.total is None else order.total
        total_spent += order.total

    discount = min((total_spent // 1000) * 5, 30)
    to_next = 1000 - (total_spent % 1000) if total_spent < 6000 else 0
    progress_percent = min((total_spent % 1000) / 1000 * 100, 100)

    loyalty = {
        'points': profile.points,
        'discount': discount,
        'tier': profile.tier,
        'to_next': to_next,
        'progress_percent': progress_percent,
    }

    return render(request, 'profile.html', {
        'user': user,
        'profile': profile,
        'orders': orders,
        'loyalty': loyalty,
        'total_spent': total_spent,
    })


@login_required
def checkout_delivery(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.info(request, "Ваша корзина пуста.")
        return redirect('cart')

    if request.method == 'POST':
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        comment = request.POST.get('comment')
        time = request.POST.get('time')

        request.session['cart'] = {}
        messages.success(request, "Заказ оформлен с доставкой! Курьер уже в пути 🚚")
        return redirect('profile')

    return render(request, 'checkout_delivery.html')

