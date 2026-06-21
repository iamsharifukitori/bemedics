from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('owner', '?? Owner'),
        ('admin', '?? Admin'),
        ('pharmacist', '?? Pharmacist'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='pharmacist')
    phone = models.CharField(max_length=15, blank=True)
    branch = models.ForeignKey('branches.Branch', on_delete=models.SET_NULL, null=True, blank=True)
    is_owner = models.BooleanField(default=False, help_text="Owner can access all branches")

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    def can_manage_branch(self, branch):
        if self.is_owner or self.role == 'owner':
            return True
        if self.role == 'admin' and self.branch == branch:
            return True
        return False
