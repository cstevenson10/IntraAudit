from django.urls import path
from . import views

app_name = 'stripe_integration'
urlpatterns = [
    path('webhook/', views.stripe_webhook_view, name='stripe-webhook'),
    path('create-checkout-session/', views.create_checkout_session_view, name='create-checkout-session'),
]