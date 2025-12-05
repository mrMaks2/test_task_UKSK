from django.http import JsonResponse
from django.views import View
from django.db import connection
from django.conf import settings
import redis
import logging

logger = logging.getLogger(__name__)

class HealthCheckView(View):
    def get(self, request):
        """Health check endpoint"""
        checks = {
            "status": "healthy",
            "database": False,
            "redis": False,
            "debug_mode": settings.DEBUG,
        }
        
        # Check database
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                checks["database"] = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            checks["database"] = False
            checks["status"] = "unhealthy"
        
        # Check Redis
        try:
            redis_client = redis.Redis.from_url(settings.REDIS_URL)
            redis_client.ping()
            checks["redis"] = True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            checks["redis"] = False
            checks["status"] = "unhealthy"
        
        status_code = 200 if checks["status"] == "healthy" else 503
        return JsonResponse(checks, status=status_code)