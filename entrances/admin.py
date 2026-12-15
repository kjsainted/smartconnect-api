from django.contrib import admin
from .models import RFIDCredential, ReaderDevice, Invitation, DurationAudit

admin.site.register(RFIDCredential)

@admin.register(ReaderDevice)
class ReaderAdmin(admin.ModelAdmin):
    list_display = ("name", "access", "active")
    readonly_fields = ("key_hash",)

@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    exclude = ("code",)
    readonly_fields = ("requester", "guest_name", "access", "site", "issued_at", "expires_at", "duration_minutes", "state", "used_at", "revoked_at", "revoked_by")
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(DurationAudit)
class AuditAdmin(admin.ModelAdmin):
    readonly_fields = ("site", "invitation", "actor", "changed_at", "previous_minutes", "new_minutes")
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
