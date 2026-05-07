from django.contrib import admin
from .models import product, Customerdetail, Order, Orderitem

# Register your models here.
admin.site.register(product)
admin.site.register(Orderitem)
admin.site.register(Customerdetail)
admin.site.register(Order)