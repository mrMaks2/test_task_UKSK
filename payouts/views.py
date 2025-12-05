from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from .models import Payout
from .serializers import PayoutSerializer, PayoutUpdateSerializer
from .tasks import process_payout
from django.db import transaction


class PayoutListCreateView(generics.ListCreateAPIView):
    """List all payouts or create a new payout."""
    
    queryset = Payout.objects.all()
    serializer_class = PayoutSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def perform_create(self, serializer):
        with transaction.atomic():
            payout = serializer.save()
        process_payout.delay(payout.id)
        self._log_payout_creation(payout)
        
        # Trigger async processing
        process_payout.delay(payout.id)
        
        # Log the creation
        self._log_payout_creation(payout)
    
    def _log_payout_creation(self, payout):
        """Log payout creation."""
        # In production, use proper logging
        print(f"Created payout {payout.id} for {payout.recipient_name}")


class PayoutDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a payout instance."""
    
    queryset = Payout.objects.all()
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on HTTP method."""
        if self.request.method in ["PUT", "PATCH"]:
            return PayoutUpdateSerializer
        return PayoutSerializer
    
    def perform_update(self, serializer):
        with transaction.atomic():
            instance = (
                Payout.objects
                .select_for_update()
                .get(pk=self.kwargs["pk"])
            )

            new_status = serializer.validated_data.get("status")
            serializer.save()

        if new_status == Payout.Status.PROCESSING:
            process_payout.delay(instance.id)
    
    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            instance = (
                Payout.objects
                .select_for_update()
                .get(pk=kwargs["pk"])
            )

            if instance.status != Payout.Status.PENDING:
                return Response(
                    {"error": "Cannot delete payout that is not in pending status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            instance.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)