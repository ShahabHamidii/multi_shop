from django.urls import path

from .views import (ProductDetailView, ProductListView, AddToWishlistView, 
                    RemoveFromWishlistView, WishlistView)

app_name = 'products'
urlpatterns = [
    path('', ProductListView.as_view(), name='listing'),
    path('<int:pk>/', ProductDetailView.as_view(), name='detail'),
    path('wishlist/', WishlistView.as_view(), name='wishlist'),
    path('wishlist/add/<int:product_id>/', AddToWishlistView.as_view(), name='add_wishlist'),
    path('wishlist/remove/<int:product_id>/', RemoveFromWishlistView.as_view(), name='remove_wishlist'),
]

