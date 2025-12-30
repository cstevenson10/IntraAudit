from django.db import models

# Create your models here.
# accounts/models.py
from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from .defaultStoreAlias import DEFAULT_STORE_ALIASES, DEFAULT_STORE_NUMBERS

def get_default_store_aliases():
    return DEFAULT_STORE_ALIASES.copy()

def get_default_store_numbers():
    return DEFAULT_STORE_NUMBERS.copy()

class CustomUserManager(BaseUserManager):
    """
    Custom user manager where email is the unique identifier
    for authentication instead of username.
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular User with the given email and password.
        """
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a SuperUser with the given email and password.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    ''' Extend the default User model to include Stripe customer ID and store aliases '''

    # Email as username
    username = None
    email = models.EmailField(('email address'), unique=True)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  

    # Use the custom manager
    objects = CustomUserManager()  

    stripe_customer_id = models.CharField(
        max_length=255,
        blank=True,         # Allows the field to be empty in forms
        null=True,          # Allows the database column to be NULL
        unique=True,        # Ensures no two users share the same Stripe ID
        db_index=True       # Creates a database index for fast lookups
    )

    # CUSTOM STORE ALIASES AND NUMBERS:
    # Store aliases
    store_name_aliases = models.JSONField(default=get_default_store_aliases)
    uses_default_aliases = models.BooleanField(default=True)

    @property
    def active_aliases(self):
        if self.uses_default_aliases:
            return get_default_store_aliases()
        return self.store_name_aliases

    # Store numbers
    store_numbers = models.JSONField(default=get_default_store_numbers)
    uses_default_store_numbers = models.BooleanField(default=True)

    @property
    def active_store_numbers(self):
        if self.uses_default_store_numbers:
            return set(get_default_store_numbers())
        return set(self.store_numbers)
    
    def __str__(self):
        return self.email

class Service(models.Model):
    ''' Services that users can subscribe to '''
    service_name = models.CharField(max_length=100)
    service_description = models.TextField()
    stripe_product_id = models.CharField(max_length=100)

    def __str__(self):
        return self.service_name

class Price(models.Model):
    ''' Represents a Price for a Service in Stripe '''
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='prices')
    # This field stores the Stripe Price ID (price_...)
    stripe_price_id = models.CharField(max_length=100)
    
    # Store price details for easy display
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='usd')
    interval = models.CharField(max_length=10, help_text="e.g., 'month' or 'year'") # 'month' or 'year'

    def __str__(self):
        return f"{self.service.service_name} - ${self.price}/{self.interval}"


class Subscription(models.Model):
    ''' Bridge model between User and Service '''
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='subscriptions' # Allow reverse lookup from User to Subscriptions (e.g., <user object>.subscriptions.all())
    )
    
    # You should also add a field for the Stripe Subscription ID itself
    stripe_subscription_id = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=False)

class SubscriptionItem(models.Model):
    ''' Represents individual items within a Subscription '''
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='items')
    price = models.ForeignKey(Price, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.subscription.user.email} - {self.price.service.service_name}"