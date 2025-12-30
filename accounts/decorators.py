from django.core.exceptions import PermissionDenied
from .models import Subscription

def user_has_service_access(function):
    """
    Decorator to check if a user has an active subscription to a specific service.
    Assumes the service_id is passed as a keyword argument in the URL.
    """
    def wrap(request, *args, **kwargs):
        # Get the service_id from the URL parameters
        service_id = kwargs.get('service_id')

        if service_id is None:
            # If the service_id is not in the URL, deny access.
            raise PermissionDenied

        # Check if an active subscription exists for this user and service
        # Query path: Subscription -> SubscriptionItem (items) -> Price (price) -> Service (service)
        has_subscription = Subscription.objects.filter(
            user=request.user,
            is_active=True,
            items__price__service__id=service_id
        ).exists()

        if has_subscription:
            # If the subscription exists, allow the user to see the view
            return function(request, *args, **kwargs)
        else:
            # Otherwise, raise a PermissionDenied exception (which results in a 403 Forbidden page)
            raise PermissionDenied

    return wrap