from django.contrib import admin
from .models import Payout


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    """Admin configuration for Payout model."""
    
    list_display = [
        "id",
        "amount",
        "currency",
        "status",
        "recipient_name",
        "created_at",
        "processed_at",
    ]
    
    list_filter = [
        "status",
        "currency",
        "created_at",
    ]
    
    search_fields = [
        "recipient_name",
        "recipient_details",
        "description",
    ]
    
    readonly_fields = [
        "created_at",
        "updated_at",
        "processed_at",
    ]
    
    fieldsets = (
        ("Basic Information", {
            "fields": ("amount", "currency", "status", "description")
        }),
        ("Recipient Information", {
            "fields": ("recipient_name", "recipient_details")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at", "processed_at")
        }),
        ("Error Information", {
            "fields": ("error_message", "metadata"),
            "classes": ("collapse",),
        }),
    )