from cart.models import Category
from products.models import Product
from django.views.generic import TemplateView


class Home(TemplateView):
    template_name = "home/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(parent__isnull=True).prefetch_related("subs")
        context["products"] = Product.objects.all()
        return context
