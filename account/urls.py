from django.urls import path
from . import views

app_name = "account"
urlpatterns = [
    path("login/", views.UserLogin.as_view(), name="login"),
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("checkotp", views.CheckOtpView.as_view(), name="check-otp"),
    path("logout", views.user_logout, name="logout"),
    path("add/address", views.AddAddressView.as_view(), name="add-address"),
    path("contact/", views.ContactView.as_view(), name="contact"),

]
