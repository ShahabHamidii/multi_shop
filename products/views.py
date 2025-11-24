from django.views.generic import DetailView, ListView, View
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Product, Color, Size, Wishlist


class ProductListView(ListView):
    model = Product
    template_name = 'products/listing.html'
    context_object_name = 'products'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Product.objects.all()
        
        # Sorting
        sort = self.request.GET.get('sort', 'latest')
        if sort == 'price_low':
            queryset = queryset.order_by('price')
        elif sort == 'price_high':
            queryset = queryset.order_by('-price')
        else:  # latest
            queryset = queryset.order_by('-id')
        
        # Price filter
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        if min_price and max_price:
            queryset = queryset.filter(price__gte=min_price, price__lte=max_price)
        
        # Color filter
        colors = self.request.GET.getlist('color')
        if colors:
            queryset = queryset.filter(color__id__in=colors).distinct()
        
        # Size filter
        sizes = self.request.GET.getlist('size')
        if sizes:
            queryset = queryset.filter(size__id__in=sizes).distinct()
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['colors'] = Color.objects.all()
        context['sizes'] = Size.objects.all()
        context['total_products'] = Product.objects.count()
        
        # Price filter counts
        context['price_0_100'] = Product.objects.filter(price__gte=0, price__lte=100).count()
        context['price_100_200'] = Product.objects.filter(price__gte=100, price__lte=200).count()
        context['price_200_300'] = Product.objects.filter(price__gte=200, price__lte=300).count()
        context['price_300_400'] = Product.objects.filter(price__gte=300, price__lte=400).count()
        context['price_400_500'] = Product.objects.filter(price__gte=400, price__lte=500).count()
        
        # Add wishlist info for authenticated users
        if self.request.user.is_authenticated:
            wishlist_products = Wishlist.objects.filter(user=self.request.user).values_list('product_id', flat=True)
            context['wishlist_products'] = list(wishlist_products)
        else:
            context['wishlist_products'] = []
        
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = 'products/detail.html'
    context_object_name = 'product'


class AddToWishlistView(LoginRequiredMixin, View):
    login_url = '/account/login/'
    
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        wishlist, created = Wishlist.objects.get_or_create(user=request.user, product=product)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'action': 'added' if created else 'already_exists',
                'message': 'Added to wishlist!' if created else 'Already in wishlist!'
            })
        
        return redirect('products:listing')


class RemoveFromWishlistView(LoginRequiredMixin, View):
    login_url = '/account/login/'
    
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        try:
            wishlist = Wishlist.objects.get(user=request.user, product=product)
            wishlist.delete()
            success = True
        except Wishlist.DoesNotExist:
            success = False
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': success,
                'message': 'Removed from wishlist!' if success else 'Not in wishlist!'
            })
        
        return redirect('products:wishlist')


class WishlistView(LoginRequiredMixin, ListView):
    model = Wishlist
    template_name = 'products/wishlist.html'
    context_object_name = 'wishlist_items'
    login_url = '/account/login/'
    
    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user).select_related('product').order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'My Wishlist'
        context['total_items'] = self.get_queryset().count()
        return context
