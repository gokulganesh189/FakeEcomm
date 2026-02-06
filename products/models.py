import uuid

from django.db import models

# Create your models here.

class Category(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, null=False)

    class Meta:
        indexes = [
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name

class Products(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255,default="test",null=False)
    source_id = models.IntegerField(null=True)
    price = models.FloatField(default=None, null=True)
    description = models.TextField(default=None, null=True)
    category = models.ForeignKey(Category, null=False, on_delete=models.CASCADE)
    image_url = models.URLField(null=True)
    rating = models.FloatField(default=None, null=True)
    count = models.IntegerField(default=None, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["source_id"]),
            models.Index(fields=["category"]),
            models.Index(fields=["title"]),
        ]

    def __str__(self):
        return self.name
