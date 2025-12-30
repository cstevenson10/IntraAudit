# accounts/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Service, Price, Subscription, SubscriptionItem
# You might need custom forms for the admin later, but let's start simple.
# from .forms import CustomUserCreationForm, CustomUserChangeForm

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    
    # Tell the admin to order by the 'email' field instead of 'username'
    ordering = ('email',)

    # Redefine the fieldsets to match your CustomUser model.
    # This explicitly tells the admin what fields to show on the user edit page.
    list_display = ('email', 'first_name', 'last_name', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('email', 'first_name', 'last_name')

    # Fieldsets for the user edit page in the admin
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'stripe_customer_id')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    # Fieldsets for the user creation page in the admin
    # This removes the 'username' field from the creation form.
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password', 'password2'),
        }),
    )

# Register your custom model with your custom admin class
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Service)
admin.site.register(Price)
admin.site.register(Subscription)
admin.site.register(SubscriptionItem)