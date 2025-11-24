import json
import requests
import logging
from django.conf import settings
from decimal import Decimal

logger = logging.getLogger(__name__)


class PayPalClient:
    def __init__(self):
        self.client_id = settings.PAYPAL_CLIENT_ID
        self.client_secret = settings.PAYPAL_CLIENT_SECRET
        self.mode = settings.PAYPAL_MODE
        
        if self.mode == 'sandbox':
            self.base_url = 'https://api-m.sandbox.paypal.com'
        else:
            self.base_url = 'https://api-m.paypal.com'
    
    def get_access_token(self):
        """Get PayPal API access token"""
        try:
            auth = (self.client_id, self.client_secret)
            headers = {'Accept': 'application/json', 'Accept-Language': 'en_US'}
            
            response = requests.post(
                f'{self.base_url}/v1/oauth2/token',
                headers=headers,
                auth=auth,
                data={'grant_type': 'client_credentials'}
            )
            
            if response.status_code == 200:
                return response.json()['access_token']
            else:
                logger.error(f"Failed to get access token: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error getting PayPal access token: {str(e)}")
            return None
    
    def create_order(self, order_obj, request=None):
        """Create a PayPal order"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                return None
            
            total = str(order_obj.get_total())
            subtotal = str(order_obj.get_total() - Decimal('10'))  # 10 is shipping
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            # Build base URL from request or use default
            if request:
                base_url = request.build_absolute_uri('/')
            else:
                base_url = settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://localhost:8000'
            
            # Remove trailing slash if present
            if base_url.endswith('/'):
                base_url = base_url[:-1]
            
            body = {
                'intent': 'CAPTURE',
                'purchase_units': [
                    {
                        'amount': {
                            'currency_code': 'USD',
                            'value': total,
                            'breakdown': {
                                'item_total': {
                                    'currency_code': 'USD',
                                    'value': subtotal
                                },
                                'shipping': {
                                    'currency_code': 'USD',
                                    'value': '10'
                                }
                            }
                        },
                        'items': self._prepare_items(order_obj)
                    }
                ],
                'application_context': {
                    'return_url': f'{base_url}/cart/payment/success/',
                    'cancel_url': f'{base_url}/cart/payment/cancel/',
                    'brand_name': 'MultiShop',
                    'user_action': 'PAY_NOW'
                }
            }
            
            response = requests.post(
                f'{self.base_url}/v2/checkout/orders',
                headers=headers,
                json=body
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                return data.get('id')
            else:
                logger.error(f"Failed to create PayPal order: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating PayPal order: {str(e)}")
            return None
    
    def capture_payment(self, paypal_order_id):
        """Capture payment for a PayPal order"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                return False
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            response = requests.post(
                f'{self.base_url}/v2/checkout/orders/{paypal_order_id}/capture',
                headers=headers
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                if data.get('status') == 'COMPLETED':
                    return True
            
            logger.error(f"Failed to capture PayPal payment: {response.text}")
            return False
            
        except Exception as e:
            logger.error(f"Error capturing PayPal payment: {str(e)}")
            return False
    
    def _prepare_items(self, order_obj):
        """Prepare items for PayPal order"""
        items = []
        for item in order_obj.items.all():
            items.append({
                'name': item.product.title[:127],  # PayPal has a 127 character limit
                'sku': str(item.product.id),
                'unit_amount': {
                    'currency_code': 'USD',
                    'value': str(item.price)
                },
                'quantity': str(item.quantity)
            })
        return items