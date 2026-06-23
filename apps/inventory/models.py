from django.db import models
from django.utils import timezone
from datetime import timedelta

class StockBatch(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='batches')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE)
    batch_number = models.CharField(max_length=100)
    expiry_date = models.DateField()
    quantity = models.PositiveIntegerField(default=0, help_text="Quantity in smallest selling units (e.g., tablets)")
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Cost per smallest selling unit")
    received_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ['product', 'branch', 'batch_number']
        ordering = ['expiry_date']

    def __str__(self):
        product = self.product
        unit_label = product.get_selling_unit_display() if hasattr(product, 'get_selling_unit_display') else 'pcs'
        return f"{product.name} - {self.batch_number} ({self.quantity} {unit_label})"

    @property
    def is_expired(self):
        return self.expiry_date < timezone.now().date()

    @property
    def days_to_expiry(self):
        return (self.expiry_date - timezone.now().date()).days

    @property
    def is_expiring_soon(self):
        return 0 < self.days_to_expiry <= 30

    @property
    def quantity_in_purchase_units(self):
        """Quantity expressed in purchase units (e.g. boxes)."""
        upu = self.product.units_per_purchase_unit
        if upu > 1:
            return self.quantity / float(upu)
        return float(self.quantity)

class StockAlert(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='alerts')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE)
    current_quantity = models.PositiveIntegerField()
    alert_quantity = models.PositiveIntegerField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"LOW STOCK: {self.product.name} - {self.current_quantity} left"
