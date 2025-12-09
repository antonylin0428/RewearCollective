from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages


class SuspensionCheckMiddleware:
    """
    Middleware to check if a user is suspended and redirect them to a suspension page.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # List of URLs that suspended users can still access
        allowed_paths = [
            reverse('account_logout'),
            '/account/logout/',
            '/suspended/',
            '/static/',
            '/media/',
        ]

        # Check if user is authenticated and has a profile
        if request.user.is_authenticated and hasattr(request.user, 'userprofile'):
            # Check if user is suspended
            if request.user.userprofile.is_suspended:
                # Allow access to logout and suspended page
                if not any(request.path.startswith(path) for path in allowed_paths):
                    return redirect('suspended')

        response = self.get_response(request)
        return response
