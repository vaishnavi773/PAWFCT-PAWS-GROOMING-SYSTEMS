from django.contrib import admin

from .models import serviceDB, SiteSettings, GalleryImage

admin.site.register(serviceDB)
admin.site.register(SiteSettings)
admin.site.register(GalleryImage)
