from django.db.utils import DatabaseError

from .models import SiteSettings


def site_settings(request):
    """Make the business details available in every template as {{ site }}."""
    try:
        site = SiteSettings.load()
    except DatabaseError:  # table not created yet (before migrate)
        site = SiteSettings()
    return {'site': site}
