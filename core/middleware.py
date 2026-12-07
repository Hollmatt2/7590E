"""Turns a refused request into a plain message and a redirect, instead of a bare error page."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class FriendlyRefusalMiddleware:
    """When a view refuses someone (PermissionDenied), send them to their own starting page with a message.

    A "403 Forbidden" page can look like a fault that somebody with the right access could fix, so a
    refused user would not know whether they were meant to have access (ambiguity log, question 11).
    The message says in words that the page is not part of their role. The view still did nothing:
    the redirect happens instead of the action, so a refused POST changes no data.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if not isinstance(exception, PermissionDenied) or not request.user.is_authenticated:
            return None
        reason = str(exception) or (
            f"That page is not part of the {request.user.get_role_display()} role, so it is not available to you."
        )
        messages.warning(request, reason + " This is how the app is set up, not a fault. You are back on your starting page.")
        return redirect("home")
