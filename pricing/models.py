from django.db import models

class DiscountRule(models.Model):
    OPERATION_CHOICES = (
        ('PERCENTAGE', 'Percentage (%)'),
        ('FIXED_AMOUNT', 'Fixed Amount (€)'),
    )
    DIRECTION_CHOICES = (
        ('DISCOUNT', 'Discount (Subtract)'),
        ('MARKUP', 'Markup (Add)'),
    )

    brand = models.CharField(max_length=100, help_text="Brand name to match, e.g., 'Kumho'")
    season = models.CharField(max_length=50, blank=True, null=True, help_text="Season to match: Sommer, Winter, Ganzjahres, or empty for all")
    diameter_min = models.IntegerField(blank=True, null=True, help_text="Minimum Rim Diameter (inclusive)")
    diameter_max = models.IntegerField(blank=True, null=True, help_text="Maximum Rim Diameter (inclusive)")
    
    operation_type = models.CharField(max_length=20, choices=OPERATION_CHOICES, default='PERCENTAGE')
    operation_direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES, default='DISCOUNT')
    discount_percentage = models.DecimalField(max_digits=6, decimal_places=2, help_text="Value to apply (e.g., 45.00 for 45% or 45€)")
    priority = models.IntegerField(default=0, help_text="Higher number means higher priority. Used to resolve conflicts.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority']

    def __str__(self):
        sz = self.season if self.season else 'All Seasons'
        dia = f"{self.diameter_min}-{self.diameter_max}\"" if (self.diameter_min and self.diameter_max) else "All Dia"
        return f"{self.brand} | {sz} | {dia} | -{self.discount_percentage}% (Pri: {self.priority})"
