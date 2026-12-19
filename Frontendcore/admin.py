from django.contrib import admin
from .models import CustomUser, Booking

admin.site.register(CustomUser)
admin.site.register(Booking)
