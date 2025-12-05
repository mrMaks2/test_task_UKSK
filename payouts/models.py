from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.db import transaction


class Payout(models.Model):
    """Model representing a payout request."""
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
    
    class Currency(models.TextChoices):
        RUB = "RUB", "Russian rubles"
        USD = "USD", "US Dollar"
        EUR = "EUR", "Euro"
        GBP = "GBP", "British Pound"
        JPY = "JPY", "Japanese Yen"
        CAD = "CAD", "Canadian Dollar"
        AUD = "AUD", "Australian Dollar"
    
    # Basic information
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
        help_text="Payout amount (must be positive)"
    )
    currency = models.CharField(
        max_length=3,
        choices=Currency.choices,
        default=Currency.RUB
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Recipient information
    recipient_name = models.CharField(max_length=255)
    recipient_details = models.TextField(
        help_text="Bank account details, IBAN, or other payment information"
    )
    
    # Additional information
    description = models.TextField(blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    # Error tracking
    error_message = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["recipient_name"]),
            models.Index(fields=["created_at"]),
        ]
    
    def __str__(self):
        return f"Payout #{self.id}: {self.amount} {self.currency} - {self.status}"
    
    def mark_as_processing(self):
        """Mark payout as processing safely."""
        with transaction.atomic():
            payout = Payout.objects.select_for_update().get(pk=self.pk)
            payout.status = self.Status.PROCESSING
            payout.save(update_fields=["status", "updated_at"])

    def mark_as_completed(self):
        """Mark payout as completed safely."""
        with transaction.atomic():
            payout = Payout.objects.select_for_update().get(pk=self.pk)
            payout.status = self.Status.COMPLETED
            payout.processed_at = timezone.now()
            payout.save(update_fields=["status", "processed_at", "updated_at"])

    def mark_as_failed(self, error_message: str = ""):
        """Mark payout as failed safely."""
        with transaction.atomic():
            payout = Payout.objects.select_for_update().get(pk=self.pk)
            payout.status = self.Status.FAILED
            payout.error_message = error_message
            payout.save(update_fields=["status", "error_message", "updated_at"])