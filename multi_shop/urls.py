from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from home.views import Home
from multi_shop import settings
from django.views.generic.base import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("account/", include("account.urls")),

    path("", include("home.urls", namespace="home")),
    path("products/", include("products.urls")),
    path("cart/", include("cart.urls")),
    path("contact/", RedirectView.as_view(pattern_name="account:contact"), name="contact"),
]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)