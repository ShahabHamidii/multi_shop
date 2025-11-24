from django.db import models
from account.models import User
from products.models import Product
from django.utils import timezone



class Category(models.Model):
    parent = models.ForeignKey('self', blank=True, null= True, on_delete=models.CASCADE, related_name='subs')
    title = models.CharField(max_length=100)
    slug = models.SlugField()
    
    def __str__(self):
        return self.title
    

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    category = models.ManyToManyField(Category, blank=True) 
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_paid = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    paypal_order_id = models.CharField(max_length=100, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_code = models.ForeignKey('DiscountCode', on_delete=models.SET_NULL, blank=True, null=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_address = models.ForeignKey('account.Address', on_delete=models.SET_NULL, blank=True, null=True)

    def __str__(self):
        return f"Order {self.id} - {self.user.phone}"
    
    def get_total(self):
        """Calculate total including shipping and discount"""
        subtotal = sum(item.total() for item in self.items.all())
        shipping = 10
        total = subtotal + shipping - self.discount_amount
        return max(total, 0)  # Ensure total doesn't go negative


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=12)
    color = models.CharField(max_length=12)
    quantity = models.IntegerField(default=1)
    price = models.PositiveIntegerField()

    def total(self):
        return self.price * self.quantity



class DiscountCode(models.Model):
    name = models.CharField(max_length=10, default='CODE', unique=True)
    discount_percentage = models.SmallIntegerField()
    quantity = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    expiry_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    
    def __str__(self):
        return self.name
    
    def is_valid(self):
        """Check if discount code is valid (active, not expired, and has quantity)"""
        if not self.is_active:
            return False
        if self.quantity <= 0:
            return False
        if self.expiry_date and timezone.now() > self.expiry_date:
            return False
        return True
    