from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('menu/', views.menu, name='menu'),
    path('about/', views.about, name='about'),
    path('contacts/', views.contacts, name='contacts'),
    path('game/', views.game, name='game'),
]
