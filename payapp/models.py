from django.db import models
# Create your models here.


class category(models.Model):
    category=models.CharField(max_length=100)
    def __str__(self):
        return self.category

class product(models.Model):
    name=models.CharField(max_length=150)
    price=models.FloatField()
    
    date=models.DateTimeField(auto_now_add=True)
    description=models.TextField(default='unknown')
    image=models.ImageField(upload_to='images/')
    category=models.ForeignKey(category,on_delete=models.CASCADE)
    
    def __str__(self):
        return self.name
class Customerdetail(models.Model):
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_address = models.CharField(max_length=300)
    customer_number = models.CharField(max_length=20)  # better than PositiveIntegerField

    def __str__(self):
        return self.customer_name


class Order(models.Model):
    customer = models.ForeignKey(Customerdetail, on_delete=models.CASCADE)
    created_date = models.DateField(auto_now_add=True)
    grand_total = models.BigIntegerField()
    payment_method = models.CharField(
        max_length=20,
        choices=[('COD', 'Cash on Delivery'), ('CARD', 'Card')],
        default='COD'
    )
    stripe_payment_id = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("shipped", "Shipped"),
            ("delivered", "Delivered"),
            ("cancelled", "Cancelled"),
        ],
        default="pending",  # ✅ lowercase
    )

    def __str__(self):
        return f"Order #{self.id} - {self.customer.customer_name}"


class Orderitem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(product, on_delete=models.CASCADE)
    image = models.CharField(max_length=300, default="No image found")
    quantity = models.PositiveIntegerField()
    price = models.PositiveIntegerField()
    total = models.IntegerField()

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

# class Payment(models.Model):
#     PAYMENT_METHODS = [
#         ("cod", "Cash on Delivery"),
#         ("card", "Card Payment"),
#     ]

#     method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default="cod")
#     card_number = models.CharField(max_length=4, blank=True, null=True)  # last 4 digits only
#     transaction_id = models.CharField(max_length=100, blank=True, null=True)  # bank reference
#     created_at = models.DateTimeField(auto_now_add=True)

#     def __str__(self):
#         if self.method == "cod":
#             return "COD"
#         return f"Card (****{self.card_number})"

class Orderhistory(models.Model):
    order_id=models.ForeignKey(Order,related_name='history',on_delete=models.CASCADE)
    current_status=models.CharField(default='unknown',max_length=20)
    status_change_at=models.DateTimeField(auto_now_add=True)
