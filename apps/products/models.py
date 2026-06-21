from django.db import models

class Manufacturer(models.Model):
    name = models.CharField(max_length=200, unique=True)
    country = models.CharField(max_length=100, blank=True)
    contact = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.name

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name

class Subcategory(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subcategories')

    class Meta:
        verbose_name_plural = 'Subcategories'
        unique_together = ['name', 'category']
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.category.name})"

class Brand(models.Model):
    name = models.CharField(max_length=200)
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.CASCADE, related_name='brands')
    subcategory = models.ForeignKey(Subcategory, on_delete=models.CASCADE, related_name='brands')

    class Meta:
        ordering = ['name']
        unique_together = ['name', 'manufacturer']

    def __str__(self):
        return f"{self.name} - {self.manufacturer.name}"

class Product(models.Model):
    name = models.CharField(max_length=200)
    barcode = models.CharField(max_length=100, unique=True, help_text="Scan with phone camera")
    sku = models.CharField(max_length=50, unique=True, help_text="Stock Keeping Unit")
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name='products')
    subcategory = models.ForeignKey(Subcategory, on_delete=models.CASCADE)
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.CASCADE)
    default_supplier = models.ForeignKey('suppliers.Supplier', on_delete=models.SET_NULL, null=True, blank=True)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    alert_quantity = models.PositiveIntegerField(default=10, help_text="Low stock alert threshold")
    is_prescription_only = models.BooleanField(default=False, help_text="Requires prescription for sale")
    has_expiry = models.BooleanField(default=True, help_text="Does this product expire?")
    is_active = models.BooleanField(default=True)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['barcode']),
            models.Index(fields=['sku']),
        ]

    def __str__(self):
        return f"{self.name} ({self.brand.name})"

    @property
    def profit_margin(self):
        if self.cost_price > 0:
            return ((self.selling_price - self.cost_price) / self.cost_price) * 100
        return 0
