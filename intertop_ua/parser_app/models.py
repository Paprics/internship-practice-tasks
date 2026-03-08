from django.db import models
from django.contrib.postgres.fields import ArrayField

class Site(models.Model):
    name = models.CharField(max_length=100, unique=True)
    url = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name


class SubCategory(models.Model):
    name = models.CharField(max_length=255)
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="subcategories")

    def __str__(self):
        return f"{self.site.name} | {self.name}"


class CategoryRawWebsite(models.Model):
    sub_category = models.ForeignKey(SubCategory, on_delete=models.CASCADE, related_name="raw_categories")
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="raw_categories")
    url = models.URLField()

    def __str__(self):
        return f"{self.site.name} | {self.sub_category.name} | {self.url}"


class Product(models.Model):
    site = models.ForeignKey(
        'Site', on_delete=models.SET_NULL, null=True
    )
    code = models.CharField(max_length=255, null=True)
    sub_category = models.ForeignKey(
        'SubCategory', on_delete=models.SET_NULL, null=True
    )
    title = models.CharField(max_length=1024, null=True)
    brand = models.CharField(max_length=512, null=True)
    images = ArrayField(
        base_field=models.URLField(max_length=5000),
        null=True,
    )
    url = models.URLField(max_length=512, null=True)
    currency = models.CharField(max_length=10, default="₴")
    price_before_discount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True
    )
    price_with_discount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True
    )
    discount_percent = models.FloatField(null=True)
    discount_amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True
    )
    rating = models.FloatField(null=True)
    reviews_count = models.FloatField(null=True)
    # created_at = models.DateTimeField(auto_now_add=True)
    # updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"{self.title}"
