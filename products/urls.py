from django.urls import path

from .views import *

urlpatterns = [
    path('get-products/', view=GetProducts.as_view(), name="fetch product details"),
    path('update/<int:id>/', view=UpdateProduct.as_view(), name="update product")
]