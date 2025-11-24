from .models import Wishlist


def wishlist_count(request):
    """Context processor to add wishlist count to all templates"""
    if request.user.is_authenticated:
        count = Wishlist.objects.filter(user=request.user).count()
        return {'wishlist_count': count}
    return {'wishlist_count': 0}