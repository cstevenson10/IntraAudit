from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from .forms import SignUpForm, LoginForm
from .models import Service, SubscriptionItem
import stripe
import logging

# Configure logger for this module
logger = logging.getLogger(__name__)

# Create your views here.

def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            # User successfully created; save and log them in
            user = form.save()
            try:
                # Create a customer object in Stripe
                customer = stripe.Customer.create(
                    email=user.email,
                    # name=f"{user.first_name} {user.last_name}" # Optional, but good practice TODO: add names ?
                )
                # Save the Stripe Customer ID to your user model
                user.stripe_customer_id = customer.id
                user.save()
            except Exception as e:
                # Handle potential errors from the Stripe API (e.g., network issues)
                # You might want to log this error and decide how to handle the user
                logger.error(f"Error creating Stripe customer for {user.email}: {e}")
                # For now, we'll let the user be created without a Stripe ID
                pass

            login(request, user)
            return redirect('accounts:dashboard') 
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            # Log the user in
            user = form.get_user()
            login(request, user)
            return redirect('accounts:dashboard')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def dashboard_view(request):
    """
    Fetches and displays the services a user is subscribed to
    and the ones that are available for subscription.
    """
    # Get the primary keys of all services the current user is subscribed to.
    # This is an efficient query that only hits the database for the IDs.
    # Assumes you've renamed the ForeignKey to 'service' as recommended.
    subscribed_service_pks = SubscriptionItem.objects.filter(
        subscription__user=request.user,
        subscription__is_active=True
    ).values_list('price__service__pk', flat=True)

    # Get the full Service objects the user is subscribed to in a single query.
    subscribed_services = Service.objects.filter(pk__in=subscribed_service_pks)

    # Get all services the user is NOT subscribed to by excluding the ones they have.
    available_services = Service.objects.exclude(pk__in=subscribed_service_pks)

    # Pass both querysets to the template for rendering.
    context = {
        'subscribed_services': subscribed_services,
        'available_services': available_services,
    }
    return render(request, 'accounts/dashboard.html', context)

@login_required
def pricing_view(request, service_product_id):
    """
    Displays the pricing options for a single service.
    """
    service = get_object_or_404(Service, pk=service_product_id)
    
    prices = service.prices.all() # 'related_name="prices"' on service ForeignKey is used here

    context = {
        'service': service,
        'prices': prices,
    }
    return render(request, 'accounts/pricing.html', context)


@login_required
def logout_view(request):
    """
    Logs out the user and redirects to the login page.
    """
    logout(request)
    return redirect('accounts:login')