import uuid
from django.db import models
from django.utils import timezone

def generate_receipt_number():
    prefix = "BM"
    date_part = timezone.now().strftime("%y%m%d")
    random_part = str(uuid.uuid4().hex)[:6].upper()
    return f"{prefix}{date_part}{random_part}"

def generate_invoice_number():
    prefix = "INV"
    date_part = timezone.now().strftime("%y%m%d")
    random_part = str(uuid.uuid4().hex)[:6].upper()
    return f"{prefix}{date_part}{random_part}"

class Sale(models.Model):
    receipt_number = models.CharField(max_length=50, unique=True, default=generate_receipt_number)
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE)
    customer = models.ForeignKey('customers.CreditCustomer', on_delete=models.SET_NULL, null=True, blank=True)
    cashier = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    sale_date = models.DateTimeField(auto_now_add=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_credit_sale = models.BooleanField(default=False)
    is_invoiced = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-sale_date']

    def __str__(self):
        return f"Receipt {self.receipt_number} - TSH {self.total:,}"

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = generate_receipt_number()
        super().save(*args, **kwargs)

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    batch = models.ForeignKey('inventory.StockBatch', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"

class Payment(models.Model):
    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('mpesa', 'M-Pesa'),
        ('card', 'Card'),
    ]
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='payments')
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=100, blank=True, help_text="M-Pesa code / Card ref / Cheque no.")
    paid_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_method_display()} - TSH {self.amount:,}"

class Invoice(models.Model):
    STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('partial', 'Partially Paid'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]
    
    invoice_number = models.CharField(max_length=50, unique=True, default=generate_invoice_number)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='invoices', null=True, blank=True)
    customer = models.ForeignKey('customers.CreditCustomer', on_delete=models.CASCADE)
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE)
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unpaid')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    is_proforma = models.BooleanField(default=False, help_text="Proforma invoice (not yet confirmed)")

    class Meta:
        ordering = ['-issue_date']

    def __str__(self):
        return f"{'Proforma' if self.is_proforma else 'Invoice'} {self.invoice_number}"

    @property
    def balance(self):
        return self.total - self.paid_amount

    @property
    def is_overdue(self):
        return not self.is_proforma and self.balance > 0 and self.due_date < timezone.now().date()
