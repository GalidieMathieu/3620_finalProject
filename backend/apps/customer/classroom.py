"""Server-owned identity for the fictional classroom workspace."""

from django.contrib.auth import get_user_model

from .models import Profile

USERNAME = "CS3620_Profil_test"


def classroom_accounts():
    profiles = Profile.objects.filter(onboarding_answers__classroom_demo=True)
    return get_user_model().objects.filter(
        pk__in=profiles.values("pk"), username=USERNAME, email=f"{USERNAME}@example.test",
        is_active=True, is_staff=False, is_superuser=False,
    )
