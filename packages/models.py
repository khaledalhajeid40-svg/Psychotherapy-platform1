from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator

User = get_user_model()

class Package(models.Model):
    """
    Session packages that users can purchase.
    """
    name = models.CharField(max_length=100, verbose_name="Package Name")
    sessions_count = models.PositiveIntegerField(verbose_name="Number of Sessions", validators=[MinValueValidator(1)])
    price_credits = models.PositiveIntegerField(verbose_name="Price in Credits", validators=[MinValueValidator(1)])
    description = models.TextField(blank=True, verbose_name="Package Description")
    is_active = models.BooleanField(default=True, verbose_name="Is Active")
    is_popular = models.BooleanField(default=False, verbose_name="Is Popular Package")
    discount_percentage = models.PositiveIntegerField(default=0, verbose_name="Discount Percentage")
    valid_for_days = models.PositiveIntegerField(default=365, verbose_name="Valid for Days", help_text="Package validity in days")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Package"
        verbose_name_plural = "Packages"
        ordering = ['price_credits']

    def __str__(self):
        return f"{self.name} - {self.sessions_count} sessions ({self.price_credits} credits)"

    @property
    def credits_per_session(self):
        """Calculate credits per session"""
        return round(self.price_credits / self.sessions_count, 2)

    @property
    def savings_percentage(self):
        """Calculate savings compared to individual session pricing"""
        # Assuming individual session costs 5 credits (this could be configurable)
        individual_cost = self.sessions_count * 5
        if individual_cost > 0:
            savings = ((individual_cost - self.price_credits) / individual_cost) * 100
            return max(0, round(savings, 1))
        return 0


class UserPackage(models.Model):
    """
    Packages purchased by users.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchased_packages')
    package = models.ForeignKey(Package, on_delete=models.CASCADE)
    sessions_remaining = models.PositiveIntegerField()
    purchase_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    credits_paid = models.PositiveIntegerField()

    class Meta:
        verbose_name = "User Package"
        verbose_name_plural = "User Packages"
        ordering = ['-purchase_date']

    def __str__(self):
        return f"{self.user.username} - {self.package.name} ({self.sessions_remaining} sessions left)"

    def use_session(self):
        """Use one session from the package"""
        if self.sessions_remaining > 0 and self.is_active:
            self.sessions_remaining -= 1
            if self.sessions_remaining == 0:
                self.is_active = False
            self.save()
            return True
        return False

    @property
    def is_expired(self):
        """Check if package has expired"""
        from django.utils import timezone
        return timezone.now() > self.expiry_date

    @property
    def usage_percentage(self):
        """Calculate usage percentage"""
        if self.package.sessions_count > 0:
            used_sessions = self.package.sessions_count - self.sessions_remaining
            return round((used_sessions / self.package.sessions_count) * 100, 1)
        return 0

