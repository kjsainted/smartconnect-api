from django.contrib import admin
from .models import AccessPoint, Dwelling, DwellingMembership, Site, AccessAuthorization, SiteWorker, SiteOperator

admin.site.register([AccessPoint, Dwelling, DwellingMembership, Site, AccessAuthorization, SiteWorker, SiteOperator])
