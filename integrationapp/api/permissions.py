import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission


class HasRubberYardApiKey(BasePermission):
    """The request carries Rubber Yard's API key in the X-Api-Key header.

    With no key configured, every request is refused.
    """

    def has_permission(self, request, view):
        expected = settings.RUBBER_YARD_API_KEY
        given = request.headers.get("X-Api-Key", "")
        return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())
