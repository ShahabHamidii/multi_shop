from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.urls import reverse
from products.models import Product
from .models import Order, OrderItem, DiscountCode
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from .payment_utils import PayPalClient
import json
import logging

logger = logging.getLogger(__name__)

class CartDetailView(View):
    def get(self, request):
        from django.conf import settings
        
        if request.user.is_authenticated:
            # Use database-based cart for authenticated users
            order, created = Order.objects.get_or_create(
                user=request.user, 
                is_paid=False
            )
            items = order.items.all()
            subtotal = sum(item.total() for item in items)
            shipping = 10
            discount = order.discount_amount if order.discount_code else 0
            total = subtotal + shipping - discount
            return render(request, "cart/cart_detail.html", {
                "items": items, 
                "order": order, 
                "subtotal": subtotal,
                "shipping": shipping,
                "discount": discount,
                "total": max(total, 0),
                "paypal_client_id": settings.PAYPAL_CLIENT_ID
            })
        else:
            # Fall back to session-based cart for anonymous users
            session_cart = request.session.get("cart", {})
            items = []
            subtotal = 0
            for key, entry in session_cart.items():
                product_id = entry.get("product_id")
                quantity = int(entry.get("quantity", 1))
                product = get_object_or_404(Product, id=product_id)
                total_price = product.price * quantity
                subtotal += total_price
                items.append({
                    "product": product,
                    "quantity": quantity,
                    "total_price": total_price,
                    "key": key,
                })
            shipping = 10
            total = subtotal + shipping
            return render(request, "cart/cart_detail.html", {
                "items": items,
                "subtotal": subtotal,
                "shipping": shipping,
                "discount": 0,
                "total": total,
                "paypal_client_id": settings.PAYPAL_CLIENT_ID
            })



class CartAddView(View):
    def post(self, request):
        product_id = request.POST.get("product_id")
        quantity = request.POST.get("quantity", 1)
        size_id = request.POST.get("size")
        color_id = request.POST.get("color")

        product = get_object_or_404(Product, id=product_id)

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            quantity = 1
        if quantity < 1:
            quantity = 1

        if request.user.is_authenticated:
            # Use database-based cart for authenticated users
            order, created = Order.objects.get_or_create(
                user=request.user, 
                is_paid=False
            )
            
            # Create or update order item
            order_item, created = OrderItem.objects.get_or_create(
                order=order,
                product=product,
                size=size_id or "",
                color=color_id or "",
                defaults={'price': product.price, 'quantity': quantity}
            )
            
            if not created:
                order_item.quantity += quantity
                order_item.save()
        else:
            # Fall back to session-based cart for anonymous users
            cart = request.session.get("cart", {})
            key = f"{product.id}:{size_id or ''}:{color_id or ''}"

            if key in cart:
                cart[key]["quantity"] += quantity
            else:
                cart[key] = {
                    "product_id": product.id,
                    "quantity": quantity,
                    "size_id": size_id,
                    "color_id": color_id,
                }

            request.session["cart"] = cart
            request.session.modified = True

        return redirect('cart:cart_detail')


class CartRemoveView(View):
    def post(self, request):
        if request.user.is_authenticated:
            # Handle database-based cart for authenticated users
            item_id = request.POST.get("item_id")
            if item_id:
                try:
                    order_item = OrderItem.objects.get(id=item_id, order__user=request.user)
                    order_item.delete()
                except OrderItem.DoesNotExist:
                    pass
        else:
            # Handle session-based cart for anonymous users
            key = request.POST.get("key")
            cart = request.session.get("cart", {})
            if key in cart:
                del cart[key]
                request.session["cart"] = cart
                request.session.modified = True
        return redirect('cart:cart_detail')


class CartUpdateView(View):
    def post(self, request):
        if request.user.is_authenticated:
            # Handle database-based cart for authenticated users
            item_id = request.POST.get("item_id")
            quantity = int(request.POST.get("quantity", 1))
            if item_id and quantity > 0:
                try:
                    order_item = OrderItem.objects.get(id=item_id, order__user=request.user)
                    order_item.quantity = quantity
                    order_item.save()
                except OrderItem.DoesNotExist:
                    pass
        else:
            # Handle session-based cart for anonymous users
            key = request.POST.get("key")
            quantity = int(request.POST.get("quantity", 1))
            cart = request.session.get("cart", {})
            if key in cart and quantity > 0:
                cart[key]["quantity"] = quantity
                request.session["cart"] = cart
                request.session.modified = True
        return redirect('cart:cart_detail')


class CheckoutView(LoginRequiredMixin, TemplateView):
    template_name = 'cart/checkout.html'
    login_url = '/account/login/'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Checkout'
        
        # Get or create order for the user
        try:
            order = Order.objects.get(user=self.request.user, is_paid=False)
            context['order'] = order
            subtotal = sum(item.total() for item in order.items.all())
            shipping = 10
            discount = order.discount_amount if order.discount_code else 0
            total = subtotal + shipping - discount
            context['subtotal'] = subtotal
            context['shipping'] = shipping
            context['total'] = max(total, 0)
            order.total_amount = context['total']
            order.save()
        except Order.DoesNotExist:
            context['order'] = None
            context['subtotal'] = 0
            context['shipping'] = 10
            context['total'] = 10
        
        # Add PayPal client ID from settings
        from django.conf import settings
        context['paypal_client_id'] = settings.PAYPAL_CLIENT_ID
        context['cart_items'] = []
        
        # Add user addresses
        from account.models import Address
        context['addresses'] = Address.objects.filter(user=self.request.user)
        
        return context
    
    def post(self, request):
        action = request.POST.get("action")
        
        # Handle adding new address
        if action == "add_address":
            from account.models import Address
            from account.form import AddressCreationForm
            
            form = AddressCreationForm(request.POST, user=request.user)
            if form.is_valid():
                address = form.save()
                
                # Return JSON response for AJAX requests
                if request.headers.get('X-Requested-With') == 'fetch':
                    return JsonResponse({
                        'success': True,
                        'message': 'Address added successfully!',
                        'address_id': address.id,
                        'address_fullname': address.fullname
                    })
                
                # Redirect for regular form submissions
                return redirect('cart:checkout')
            else:
                # Return JSON response for AJAX requests
                if request.headers.get('X-Requested-With') == 'fetch':
                    return JsonResponse({
                        'success': False,
                        'message': 'Failed to save address. Please check your information.',
                        'errors': form.errors
                    })
                
                # Return to checkout with form errors for regular submissions
                context = self.get_context_data()
                context['address_form'] = form
                context['form_errors'] = form.errors
                return self.render_to_response(context)
        
        next_page = request.POST.get("next")
        if next_page:
            return HttpResponseRedirect(next_page)

class ApplyDiscountView(LoginRequiredMixin, View):
    login_url = '/account/login/'
    
    def _resolve_redirect(self, redirect_to):
        """Convert URL name to path if needed"""
        if ':' in redirect_to:
            return reverse(redirect_to)
        return redirect_to
    
    def post(self, request, pk):
        from django.contrib import messages
        
        code = request.POST.get("discount_code", "").strip()
        redirect_to = request.POST.get("redirect_to", "cart:checkout")  # Default to checkout, can be overridden
        order = get_object_or_404(Order, id=pk, user=request.user)
        
        # Resolve redirect URL (handle both URL names and paths)
        redirect_url = self._resolve_redirect(redirect_to)
        
        if not code:
            messages.error(request, "Please enter a discount code.")
            return redirect(redirect_url)
        
        try:
            discount_code = DiscountCode.objects.get(name=code)
        except DiscountCode.DoesNotExist:
            messages.error(request, "Invalid discount code.")
            return redirect(redirect_url)
        
        # Validate discount code
        if not discount_code.is_valid():
            if not discount_code.is_active:
                messages.error(request, "This discount code is no longer active.")
            elif discount_code.quantity <= 0:
                messages.error(request, "This discount code is no longer available.")
            else:
                messages.error(request, "This discount code has expired.")
            return redirect(redirect_url)
        
        if order.discount_code:
            messages.warning(request, "A discount code is already applied to this order.")
            return redirect(redirect_url)
        
        # Check if cart has items
        if not order.items.exists():
            messages.error(request, "Your cart is empty. Add items before applying discount.")
            return redirect(reverse('cart:cart_detail'))
        
        # Calculate discount amount (percentage-based)
        subtotal = sum(item.total() for item in order.items.all())
        discount_amount = (subtotal * discount_code.discount_percentage) / 100
        
        # Apply discount
        order.discount_code = discount_code
        order.discount_amount = discount_amount
        order.save()
        
        # Reduce discount code quantity
        discount_code.quantity -= 1
        discount_code.save()
        
        messages.success(request, f"Discount code '{code}' applied successfully! You save ${discount_amount:.2f}")
        return redirect(redirect_url)
        
        


class CreatePaymentView(LoginRequiredMixin, View):
    """Create a PayPal order and return the PayPal order ID"""
    login_url = '/account/login/'
    
    def post(self, request):
        try:
            order = Order.objects.get(user=request.user, is_paid=False)
            
            # Validate cart has items
            if not order.items.exists():
                return JsonResponse({'success': False, 'error': 'Your cart is empty'}, status=400)
            
            # Validate address is selected
            selected_address_id = request.POST.get('selected_address_id')
            if selected_address_id:
                try:
                    from account.models import Address
                    address = Address.objects.get(id=selected_address_id, user=request.user)
                    order.shipping_address = address
                    order.save()
                except Address.DoesNotExist:
                    return JsonResponse({'success': False, 'error': 'Invalid address selected'}, status=400)
            elif not order.shipping_address:
                return JsonResponse({'success': False, 'error': 'Please select a shipping address'}, status=400)
            
            # Create PayPal order
            paypal_client = PayPalClient()
            paypal_order_id = paypal_client.create_order(order, request=request)
            
            if paypal_order_id:
                order.paypal_order_id = paypal_order_id
                order.status = 'processing'
                order.save()
                return JsonResponse({'success': True, 'order_id': paypal_order_id})
            else:
                return JsonResponse({'success': False, 'error': 'Failed to create PayPal order'}, status=400)
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'No active order found'}, status=404)
        except Exception as e:
            logger.error(f"Error in CreatePaymentView: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)


class PaymentSuccessView(LoginRequiredMixin, View):
    """Handle successful PayPal payment"""
    login_url = '/account/login/'
    
    def get(self, request):
        paypal_order_id = request.GET.get('token')
        
        if not paypal_order_id:
            return redirect('cart:cart_detail')
        
        try:
            order = Order.objects.get(user=request.user, paypal_order_id=paypal_order_id)
            
            # Capture payment
            paypal_client = PayPalClient()
            if paypal_client.capture_payment(paypal_order_id):
                order.is_paid = True
                order.status = 'completed'
                order.save()
                
                # Clear cart on next order creation
                return render(request, 'cart/payment_success.html', {'order': order})
            else:
                return render(request, 'cart/payment_error.html', {
                    'error': 'Failed to capture payment. Please try again.'
                })
        except Order.DoesNotExist:
            return render(request, 'cart/payment_error.html', {
                'error': 'Order not found.'
            })
        except Exception as e:
            logger.error(f"Error in PaymentSuccessView: {str(e)}")
            return render(request, 'cart/payment_error.html', {
                'error': 'An error occurred processing your payment.'
            })


class PaymentCancelView(LoginRequiredMixin, View):
    """Handle cancelled PayPal payment"""
    login_url = '/account/login/'
    
    def get(self, request):
        paypal_order_id = request.GET.get('token')
        
        if paypal_order_id:
            try:
                order = Order.objects.get(user=request.user, paypal_order_id=paypal_order_id)
                order.status = 'cancelled'
                order.save()
            except Order.DoesNotExist:
                pass
        
        return render(request, 'cart/payment_cancelled.html')


class RemoveDiscountView(LoginRequiredMixin, View):
    """Remove applied discount code from order"""
    login_url = '/account/login/'
    
    def _resolve_redirect(self, redirect_to):
        """Convert URL name to path if needed"""
        if ':' in redirect_to:
            return reverse(redirect_to)
        return redirect_to
    
    def post(self, request, pk):
        from django.contrib import messages
        
        redirect_to = request.POST.get("redirect_to", "cart:checkout")
        order = get_object_or_404(Order, id=pk, user=request.user)
        
        # Resolve redirect URL (handle both URL names and paths)
        redirect_url = self._resolve_redirect(redirect_to)
        
        if order.discount_code:
            # Restore discount code quantity
            discount_code = order.discount_code
            discount_code.quantity += 1
            discount_code.save()
            
            # Remove discount from order
            order.discount_code = None
            order.discount_amount = 0
            order.save()
            
            messages.success(request, "Discount code removed successfully.")
        else:
            messages.info(request, "No discount code applied to this order.")
        
        return redirect(redirect_url)