from django.db import models


class Product(models.Model):
    full_name = models.CharField(max_length=500, blank=True, null=True)
    product_code = models.CharField(max_length=100, unique=True)
    color = models.CharField(max_length=100, blank=True, null=True)
    memory = models.CharField(max_length=50, blank=True, null=True)
    manufacturer = models.CharField(max_length=200, blank=True, null=True)
    regular_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    images_urls = models.TextField(blank=True, null=True)
    reviews_count = models.IntegerField(default=0)
    screen_diagonal = models.CharField(max_length=50, blank=True, null=True)
    screen_resolution = models.CharField(max_length=100, blank=True, null=True)
    characteristics = models.TextField(blank=True, null=True)
    source_url = models.URLField(blank=True, null=True)
    parsed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_code} - {self.full_name[:30]}"