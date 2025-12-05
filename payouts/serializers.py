from rest_framework import serializers
from .models import Payout


class PayoutSerializer(serializers.ModelSerializer):
    """Serializer for Payout model."""
    
    class Meta:
        model = Payout
        fields = [
            "id",
            "amount",
            "currency",
            "status",
            "recipient_name",
            "recipient_details",
            "description",
            "metadata",
            "created_at",
            "updated_at",
            "processed_at",
            "error_message",
        ]
        read_only_fields = [
            "id",
            "status",
            "created_at",
            "updated_at",
            "processed_at",
            "error_message",
            "metadata",
        ]
    
    def validate_amount(self, value):
        """Validate that amount is positive."""
        if value <= 0:
            raise serializers.ValidationError("Amount must be positive.")
        return value
    
    def validate_recipient_details(self, value):
        """Validate recipient details length."""
        if len(value) < 5:
            raise serializers.ValidationError(
                "Recipient details must be at least 5 characters long."
            )
        return value
    
    def validate(self, data):
        """Additional validation."""
        # Add custom validation logic here if needed
        return data


class PayoutUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating Payout (partial updates)."""
    
    class Meta:
        model = Payout
        fields = [
            "status",
            "description",
            "error_message",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
    
    def validate_status(self, value):
        """Validate status transitions."""
        instance = self.instance
        
        # Define allowed status transitions
        allowed_transitions = {
            Payout.Status.PENDING: [Payout.Status.PROCESSING, Payout.Status.CANCELLED],
            Payout.Status.PROCESSING: [Payout.Status.COMPLETED, Payout.Status.FAILED],
            Payout.Status.COMPLETED: [],
            Payout.Status.FAILED: [Payout.Status.PROCESSING],
            Payout.Status.CANCELLED: [],
        }
        
        if instance:
            current_status = instance.status
            if value not in allowed_transitions.get(current_status, []):
                raise serializers.ValidationError(
                    f"Cannot transition from {current_status} to {value}"
                )
        
        return value