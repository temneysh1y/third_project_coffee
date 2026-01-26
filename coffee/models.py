# coffee/models.py
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import IntegrityError

class Product(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=200)
    price = models.PositiveIntegerField(default=0)  # в рублях
    image = models.CharField(max_length=255, blank=True)  # путь в static, например 'images/coffee_latte.png'
    description = models.TextField(blank=True)

    def average_rating(self):
        qs = self.reviews.all()
        if not qs.exists():
            return 0
        return round(qs.aggregate(models.Avg('rating'))['rating__avg'] or 0, 2)

    def reviews_count(self):
        return self.reviews.count()

    def __str__(self):
        return self.name


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField()  # 1..5
    text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('product', 'user')

    def __str__(self):
        return f'{self.user.username} — {self.product.name} ({self.rating})'


class Order(models.Model):
    DELIVERY_CHOICES = [('pickup', 'Самовывоз'), ('courier', 'Доставка курьером')]
    STATUS_CHOICES = [('new', 'Новый'), ('paid', 'Оплачен'), ('shipped', 'В пути'), ('done', 'Выполнен'), ('cancel', 'Отменён')]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    address = models.TextField(blank=True)
    delivery_type = models.CharField(max_length=20, choices=DELIVERY_CHOICES, default='pickup')
    total = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    notes = models.TextField(blank=True)
    used_points = models.PositiveIntegerField(default=0)
    earned_points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f'Order #{self.id} — {self.status} — {self.total} ₽'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, null=True, blank=True)
    price = models.PositiveIntegerField()
    qty = models.PositiveIntegerField(default=1)

    def line_total(self):
        return self.price * self.qty

    def __str__(self):
        return f'{self.product.name if self.product else "Товар"} × {self.qty}'


class Profile(models.Model):
    TIER_CHOICES = (
        ('bronze', 'Bronze'),
        ('silver', 'Silver'),
        ('gold', 'Gold'),
        ('platinum', 'Platinum'),
        ('diamond', 'Diamond'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    points = models.PositiveIntegerField(default=0)
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='bronze')

    def update_tier(self):
        if self.points >= 7000:
            self.tier = 'diamond'
        elif self.points >= 4000:
            self.tier = 'platinum'
        elif self.points >= 2000:
            self.tier = 'gold'
        elif self.points >= 1000:
            self.tier = 'silver'
        else:
            self.tier = 'bronze'
        self.save()

    def discount_percent(self):
        discount = (self.points // 1000) * 5
        return min(discount, 30)

    def points_to_next(self):
        if self.points < 1000:
            next_thresh = 1000
        elif self.points < 2000:
            next_thresh = 2000
        elif self.points < 4000:
            next_thresh = 4000
        elif self.points < 7000:
            next_thresh = 7000
        else:
            return 0
        return next_thresh - self.points

    def __str__(self):
        return f'{self.user.username} — {self.points} pts — {self.tier}'


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    """
    Создаёт профиль пользователя безопасно (get_or_create).
    Обрабатывает редкие гонки через IntegrityError.
    """
    if created:
        try:
            Profile.objects.get_or_create(user=instance)
        except IntegrityError:
            # если кто-то параллельно уже создал профиль — игнорируем
            pass
