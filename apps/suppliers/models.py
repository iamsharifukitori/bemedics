from django.db import models

class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    tax_pin = models.CharField(max_length=50, blank=True, help_text="KRA PIN / Tax ID")
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="0 = no credit")
    current_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Amount owed to supplier")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def available_credit(self):
        if self.credit_limit > 0:
            return self.credit_limit - self.current_balance
        return 0
