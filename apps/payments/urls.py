from django.urls import path
from . import views

urlpatterns = [
    path('payments/intent/', views.CreatePaymentIntentView.as_view(), name='create-payment-intent'),
    path('payments/history/', views.PaymentHistoryView.as_view(), name='payment-history'),
    path('payments/<uuid:payment_id>/refund/', views.RefundView.as_view(), name='payment-refund'),
    path('payments/stripe/connect/', views.SellerStripeConnectView.as_view(), name='stripe-connect'),
    path('payments/webhook/stripe/', views.StripeWebhookView.as_view(), name='stripe-webhook'),
]
