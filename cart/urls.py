from django.urls import path

from cart.views import (CartDetailView, CartAddView, CartRemoveView, 
                        CartUpdateView, CheckoutView, CreatePaymentView, 
                        PaymentSuccessView, PaymentCancelView, ApplyDiscountView,
                        RemoveDiscountView)

app_name = "cart"
urlpatterns = [
    path("detail", CartDetailView.as_view(), name="cart_detail"),
    path("add", CartAddView.as_view(), name="cart_add"),
    path("remove", CartRemoveView.as_view(), name="cart_remove"),
    path("update", CartUpdateView.as_view(), name="cart_update"),
    path("checkout", CheckoutView.as_view(), name="checkout"),
    path("payment/create", CreatePaymentView.as_view(), name="create_payment"),
    path("payment/success/", PaymentSuccessView.as_view(), name="payment_success"),
    path("payment/cancel/", PaymentCancelView.as_view(), name="payment_cancel"),
    path("applydiscount/<int:pk>", ApplyDiscountView.as_view(), name="apply_discount"),
    path("removediscount/<int:pk>", RemoveDiscountView.as_view(), name="remove_discount"),
]