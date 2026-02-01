from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Company(models.Model):
    """
    Company profile for business users.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='company_profile')
    company_name = models.CharField(max_length=200, verbose_name="Company Name")
    industry = models.CharField(max_length=100, verbose_name="Industry", help_text="e.g., Education, Technology, Healthcare")
    employees_count = models.PositiveIntegerField(verbose_name="Number of Employees")
    license_number = models.CharField(max_length=50, unique=True, verbose_name="License Number")
    address = models.TextField(blank=True, verbose_name="Company Address")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Company Phone")
    website = models.URLField(blank=True, verbose_name="Company Website")
    description = models.TextField(blank=True, verbose_name="Company Description")
    logo = models.ImageField(upload_to='company_logos/', blank=True, null=True, verbose_name="Company Logo")
    is_verified = models.BooleanField(default=False, verbose_name="Is Verified")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.company_name} ({self.user.username})"

    @property
    def is_complete(self):
        """Check if company profile is complete"""
        required_fields = [self.company_name, self.industry, self.employees_count, self.license_number]
        return all(field for field in required_fields)

