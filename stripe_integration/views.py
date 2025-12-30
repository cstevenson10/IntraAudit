import stripe
from stripe.error import SignatureVerificationError 
import logging 
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from accounts.models import CustomUser, Subscription, Price, SubscriptionItem

# Get a logger instance for this file
logger = logging.getLogger(__name__)


@login_required
@require_POST
def create_checkout_session_view(request):
    """
    Creates a Stripe Checkout Session for a given service.
    """
    try:
        # Get the service ID from the POST data sent by the JavaScript
        stripe_price_id = request.POST.get('stripe_price_id')

        # Create the Stripe Checkout Session
        checkout_session = stripe.checkout.Session.create(
            customer=request.user.stripe_customer_id,
            payment_method_types=['card'],
            line_items=[
                {
                    'price': stripe_price_id, # This should be the Stripe Price ID
                    'quantity': 1,
                },
            ],
            mode='subscription',
            # Define the URLs for success and cancellation
            success_url=request.build_absolute_uri('/accounts/dashboard'), # Redirect back to the dashboard
            cancel_url=request.build_absolute_uri('/accounts/dashboard'), #TODO: bring back to pricing page
        )
        # Return the session ID to the frontend
        return JsonResponse({'id': checkout_session.id})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@csrf_exempt
def stripe_webhook_view(request):
    """
    Handles incoming webhook events from Stripe.
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        # Invalid payload
        logger.warning("Webhook received with invalid payload.")
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        logger.warning("Webhook received with invalid signature.")
        return HttpResponse(status=400)

    # --- Handle Successful Checkout ---
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # For subscription mode, the subscription creation is handled by customer.subscription.created
        # This event just confirms the checkout was successful
        logger.info(f"Checkout session {session.id} completed for customer {session.get('customer')}")
        # Subscription details will be handled by the customer.subscription.created event
        return HttpResponse(status=200)

    # --- Handle Subscription Created ---
    elif event['type'] == 'customer.subscription.created':
        subscription_data = event['data']['object']
        try:
            # Get the user
            stripe_customer_id = subscription_data.get('customer')
            user = CustomUser.objects.get(stripe_customer_id=stripe_customer_id)

            # Get the subscription ID
            stripe_subscription_id = subscription_data.get('id')

            # Create or update Subscription
            subscription, created = Subscription.objects.get_or_create(
                stripe_subscription_id=stripe_subscription_id,
                defaults={
                    'user': user,
                    'is_active': True
                }
            )

            # If subscription already existed, make sure it's active
            if not created:
                subscription.is_active = True
                subscription.save()

            # Get subscription items from Stripe
            subscription_items = subscription_data.get('items', {}).get('data', [])

            # Loop through each item in the subscription
            for item in subscription_items:
                stripe_price_id = item.get('price', {}).get('id')

                try:
                    # Find the corresponding Price object in your database
                    price_obj = Price.objects.get(stripe_price_id=stripe_price_id)

                    # Create a new SubscriptionItem (avoid duplicates)
                    SubscriptionItem.objects.get_or_create(
                        subscription=subscription,
                        price=price_obj
                    )
                    logger.info(f"Successfully created/updated subscription {stripe_subscription_id} for {user.email}")

                except Price.DoesNotExist:
                    logger.error(f"Webhook Error: Price with ID {stripe_price_id} not found in database.")
                    # Continue to the next item even if one fails
                    continue

        except CustomUser.DoesNotExist:
            logger.error(f"Webhook Error: User with Stripe customer ID {stripe_customer_id} not found.")
            return HttpResponse(status=404)
        except Exception as e:
            logger.error(f"Error processing subscription.created event: {e}")
            return HttpResponse(status=500)

#TODO:
    # --- Handle Unsuccessful Payments ---
    elif event['type'] == 'invoice.payment_failed':
        invoice = event['data']['object']
        stripe_customer_id = invoice.get('customer')
        stripe_subscription_id = invoice.get('subscription')
        
        # Use logger.warning for events that are not critical errors but require attention
        logger.warning(
            f"Payment failed for user with Stripe Customer ID: {stripe_customer_id}. "
            f"Subscription ID: {stripe_subscription_id}. "
            f"Reason: {invoice.get('billing_reason')}"
        )
        # You could also add logic here to email the user or mark their subscription as past_due

    # --- Handle Cancellations ---
    elif event['type'] == 'customer.subscription.deleted':
        subscription_data = event['data']['object']
        stripe_subscription_id = subscription_data.get('id')

        try:
            subscription = Subscription.objects.get(stripe_subscription_id=stripe_subscription_id)
            subscription.is_active = False
            subscription.save()
            
            logger.info(f"Successfully deactivated subscription {stripe_subscription_id}")
            
        except Subscription.DoesNotExist:
            logger.error(f"Webhook Error: Tried to deactivate a subscription that does not exist: {stripe_subscription_id}")
            return HttpResponse(status=404)

    else:
        logger.info(f"Received unhandled event type: {event['type']}")

    return HttpResponse(status=200)