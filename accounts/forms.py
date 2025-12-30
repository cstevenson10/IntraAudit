from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser

class SignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        # You can add more fields here if you want to collect more info
        # For now, we'll stick with the defaults (username, password 1, password 2)

        # My changes:
            # required to tell django to use CustomUser (more stuff in admin.py in this app):

        model = CustomUser
        fields = ('email',)  # Define the fields you want on the sign-up form
            # end required to tell django to use CustomUser

        pass

class LoginForm(AuthenticationForm):
    # You can customize the login form if needed
    # TODO: is this where I can add checking for email only usernames?
    pass