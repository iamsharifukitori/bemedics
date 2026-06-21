from django.db import models

class CreditCustomer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    id_number = models.CharField(max_length=50, blank=True, help_text="National ID / Passport")
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Maximum credit allowed")
    current_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Amount owing")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.phone}"

    @property
    def available_credit(self):
        if self.credit_limit > 0:
            return max(0, self.credit_limit - self.current_balance)
        return 0

    @property
    def has_exceeded_limit(self):
        return self.credit_limit > 0 and self.current_balance >= self.credit_limit
