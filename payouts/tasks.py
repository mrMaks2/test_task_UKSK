import time
import random
from celery import shared_task
from .models import Payout
from django.db import transaction
from django.db.models import F
from django.db.utils import OperationalError


@shared_task(bind=True, max_retries=3)
def process_payout(self, payout_id: int):
    """
    Process a payout asynchronously.
    
    This task simulates the payout processing:
    1. Marks payout as processing
    2. Simulates some processing time
    3. Randomly succeeds or fails
    4. Updates payout status
    """
    try:
        with transaction.atomic():
            payout = (
                Payout.objects
                .select_for_update()
                .get(id=payout_id)
            )
            
            if payout.status in [Payout.Status.COMPLETED, Payout.Status.FAILED]:
                return {
                    "payout_id": payout_id,
                    "status": payout.status,
                    "processed_at": payout.processed_at.isoformat() if payout.processed_at else None,
                }

            payout.mark_as_processing()

        processing_time = random.uniform(30, 60)
        time.sleep(processing_time)

        if random.random() < 0.9:
            payout.mark_as_completed()
        else:
            payout.mark_as_failed("Simulated processing failure")

        return {
            "payout_id": payout_id,
            "status": payout.status,
            "processed_at": payout.processed_at.isoformat() if payout.processed_at else None
        }

    except Payout.DoesNotExist:
        self.retry(countdown=5)
    except OperationalError as exc:
        # Deadlock-safe retry
        self.retry(countdown=5, exc=exc)


@shared_task
def cleanup_old_payouts(days_old: int = 30):
    """
    Clean up old completed payouts.
    
    Args:
        days_old: Delete payouts older than this many days
    """
    from django.utils import timezone
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=days_old)
    
    # Delete old completed payouts
    deleted_count, _ = Payout.objects.filter(
        status=Payout.Status.COMPLETED,
        processed_at__lt=cutoff_date
    ).delete()
    
    print(f"Cleaned up {deleted_count} old payouts")
    return deleted_count