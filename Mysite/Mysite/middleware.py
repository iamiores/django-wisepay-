from django.shortcuts import redirect
from django.conf import settings
from django.urls import reverse

class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Шляхи, які доступні без входу в акаунт
        allowed_paths = [
            reverse('login'),
            reverse('register'),
        ]

        # Якщо користувач не увійшов і шлях не у списку дозволених -> перенаправлення на вхід
        if not request.user.is_authenticated and request.path not in allowed_paths:
            return redirect(settings.LOGIN_URL)

        return self.get_response(request)
