from django.contrib import admin
from .models import AccessPoint, Dwelling, DwellingMembership, Site

admin.site.register([AccessPoint, Dwelling, DwellingMembership, Site])
