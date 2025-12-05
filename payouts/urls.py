from django.urls import path
from . import views

app_name = "payouts"

urlpatterns = [
    path("payouts/", views.PayoutListCreateView.as_view(), name="payout-list"),
    path("payouts/<int:pk>/", views.PayoutDetailView.as_view(), name="payout-detail"),
]