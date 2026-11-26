from django.contrib import admin
from .models import Person


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "user")
    readonly_fields = ("previous_phone",)
    search_fields = ("email", "first_name", "last_name", "user__username")
