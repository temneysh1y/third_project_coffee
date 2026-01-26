# coffee/management/commands/load_products.py
from django.core.management.base import BaseCommand
from coffee.models import Product

PRODUCTS = [
    {
        'slug': 'latte',
        'name': 'Латте',
        'price': 160,
        'image': 'images/coffee_latte.png',
        'description': 'Нежный латте с бархатистой пенкой'
    },
    {
        'slug': 'espresso',
        'name': 'Эспрессо',
        'price': 120,
        'image': 'images/coffee_espresso.png',
        'description': 'Крепкий и ароматный. Классический вкус'
    },
    {
        'slug': 'capp',
        'name': 'Капучино',
        'price': 150,
        'image': 'images/coffee_capp.png',
        'description': 'Идеальный капучино с кремовой пенкой'
    },
    {
        'slug': 'americano',
        'name': 'Американо',
        'price': 130,
        'image': 'images/coffee_americano.png',
        'description': 'Классический бодрящий американо'
    },
    {
        'slug': 'cheesecake',
        'name': 'Чизкейк',
        'price': 200,
        'image': 'images/cheesecake.png',
        'description': 'Домашний чизкейк к кофе'
    },
]

class Command(BaseCommand):
    help = 'Load initial products into database'

    def handle(self, *args, **kwargs):
        for p in PRODUCTS:
            product, created = Product.objects.get_or_create(slug=p['slug'], defaults=p)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Создан продукт: {p['name']}"))
            else:
                self.stdout.write(f"Продукт уже существует: {p['name']}")
