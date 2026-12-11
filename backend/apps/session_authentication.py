"""Bind requests from a loaded React workspace to its expected session."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied


def session_matches(request, user):
    expected = request.headers.get("X-Northstar-Session-User")
    return expected is None or expected == str(user.pk)


class WorkspaceSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        authenticated = super().authenticate(request)
        if authenticated and not session_matches(request, authenticated[0]):
            raise PermissionDenied("Your active account changed. Refresh your session.")
        return authenticated
