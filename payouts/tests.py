import json
from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Payout
from .tasks import process_payout


class PayoutModelTests(TestCase):
    """Test Payout model."""
    
    def test_create_payout(self):
        """Test creating a payout."""
        payout = Payout.objects.create(
            amount=100.50,
            currency=Payout.Currency.USD,
            recipient_name="John Doe",
            recipient_details="IBAN: GB29NWBK60161331926819",
            description="Test payout",
        )
        
        self.assertEqual(payout.status, Payout.Status.PENDING)
        self.assertEqual(payout.amount, 100.50)
        self.assertEqual(payout.currency, Payout.Currency.USD)
        self.assertEqual(payout.recipient_name, "John Doe")
    
    def test_payout_str_method(self):
        """Test string representation of payout."""
        payout = Payout.objects.create(
            amount=100.50,
            currency=Payout.Currency.USD,
            recipient_name="John Doe",
            recipient_details="Test details",
        )
        
        expected_str = f"Payout #{payout.id}: 100.50 USD - pending"
        self.assertEqual(str(payout), expected_str)
    
    def test_status_transitions(self):
        """Test status transition methods."""
        payout = Payout.objects.create(
            amount=100.50,
            currency=Payout.Currency.USD,
            recipient_name="John Doe",
            recipient_details="Test details",
        )
        
        # Test processing
        payout.mark_as_processing()
        self.assertEqual(payout.status, Payout.Status.PROCESSING)
        
        # Test completion
        payout.mark_as_completed()
        self.assertEqual(payout.status, Payout.Status.COMPLETED)
        self.assertIsNotNone(payout.processed_at)
        
        # Test failure
        payout2 = Payout.objects.create(
            amount=200,
            currency=Payout.Currency.USD,
            recipient_name="Jane Doe",
            recipient_details="Test details",
        )
        
        payout2.mark_as_failed("Test error")
        self.assertEqual(payout2.status, Payout.Status.FAILED)
        self.assertEqual(payout2.error_message, "Test error")


class PayoutAPITests(APITestCase):
    """Test Payout API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.payout_data = {
            "amount": "100.50",
            "currency": "USD",
            "recipient_name": "John Doe",
            "recipient_details": "IBAN: GB29NWBK60161331926819",
            "description": "Test payout",
        }
        
        self.payout = Payout.objects.create(
            amount=200.00,
            currency=Payout.Currency.EUR,
            recipient_name="Jane Doe",
            recipient_details="Account: 123456789",
            status=Payout.Status.PENDING,
        )
    
    def test_create_payout_success(self):
        """Test successful payout creation."""
        url = reverse("payouts:payout-list")
        
        with patch("payouts.views.process_payout.delay") as mock_task:
            response = self.client.post(
                url,
                data=json.dumps(self.payout_data),
                content_type="application/json",
            )
            
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(Payout.objects.count(), 2)
            
            # Verify task was called
            payout_id = response.data["id"]
            mock_task.assert_called_once_with(payout_id)
            
            # Verify response data
            self.assertEqual(response.data["amount"], "100.50")
            self.assertEqual(response.data["currency"], "USD")
            self.assertEqual(response.data["status"], "pending")
            self.assertEqual(response.data["recipient_name"], "John Doe")
    
    def test_create_payout_invalid_amount(self):
        """Test payout creation with invalid amount."""
        invalid_data = self.payout_data.copy()
        invalid_data["amount"] = "-100.50"
        
        url = reverse("payouts:payout-list")
        response = self.client.post(
            url,
            data=json.dumps(invalid_data),
            content_type="application/json",
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", response.data)
    
    def test_get_payout_list(self):
        """Test getting list of payouts."""
        url = reverse("payouts:payout-list")
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
    
    def test_get_payout_detail(self):
        """Test getting payout details."""
        url = reverse("payouts:payout-detail", args=[self.payout.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.payout.id)
        self.assertEqual(response.data["amount"], "200.00")
        self.assertEqual(response.data["currency"], "EUR")
    
    def test_update_payout_status(self):
        """Test updating payout status."""
        url = reverse("payouts:payout-detail", args=[self.payout.id])
        
        update_data = {
            "status": Payout.Status.PROCESSING,
        }
        
        with patch("payouts.views.process_payout.delay") as mock_task:
            response = self.client.patch(
                url,
                data=json.dumps(update_data),
                content_type="application/json",
            )
            
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            
            # Verify task was called for processing status
            mock_task.assert_called_once_with(self.payout.id)
    
    def test_delete_pending_payout(self):
        """Test deleting a pending payout."""
        url = reverse("payouts:payout-detail", args=[self.payout.id])
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Payout.objects.count(), 0)
    
    def test_delete_non_pending_payout(self):
        """Test deleting a non-pending payout should fail."""
        self.payout.status = Payout.Status.COMPLETED
        self.payout.save()
        
        url = reverse("payouts:payout-detail", args=[self.payout.id])
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Payout.objects.count(), 1)


class CeleryTaskTests(TestCase):
    """Test Celery tasks."""
    
    @patch("payouts.tasks.time.sleep")
    @patch("payouts.tasks.random")
    def test_process_payout_task(self, mock_random, mock_sleep):
        """Test the process_payout task."""
        # Create a payout
        payout = Payout.objects.create(
            amount=100.50,
            currency=Payout.Currency.USD,
            recipient_name="John Doe",
            recipient_details="Test details",
        )
        
        # Mock random to return success
        mock_random.random.return_value = 0.5  # 50% - will succeed
        mock_random.uniform.return_value = 0.1  # Short sleep
        
        # Call the task
        result = process_payout(payout.id)
        
        # Refresh from database
        payout.refresh_from_db()
        
        # Verify payout was processed
        self.assertEqual(payout.status, Payout.Status.COMPLETED)
        self.assertIsNotNone(payout.processed_at)
        
        # Verify sleep was called
        mock_sleep.assert_called_once_with(0.1)
    
    @patch("payouts.tasks.Payout.objects.get")
    def test_process_payout_not_found(self, mock_get):
        """Test task when payout is not found."""
        mock_get.side_effect = Payout.DoesNotExist
        
        # This should not raise an exception
        try:
            process_payout.apply(args=[999])
        except Exception as e:
            self.fail(f"Task should handle missing payout gracefully: {e}")