import traceback
import requests

from django.core.cache import cache
from django.shortcuts import render
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status

from .models import Products, Category

class GetProducts(APIView):
    permission_classes = [IsAuthenticated]

    CACHE_KEY = "all_products"
    CACHE_TTL = 60 * 10  # 10 minutes

    def fetch_from_fakestore(self):
        response = requests.get("https://fakestoreapi.com/products", timeout=10)
        response.raise_for_status()
        return response.json()
    
    def filter_in_cache(self, cache_values, field, search_value):
      
        if not search_value:
            return cache_values

        result = []
       
        for item in cache_values:
        
            print("=====================", item.get(field, "No Name"))
            if item.get(field, "No Name") == search_value:
                result.append(item)
        return result

    def get(self, request):
        """
        Api to fetch product details if data is in cache pull product details from cache else from external sorce add to db and save in cache
        """
        try:
            title_value = request.query_params.get("title")
            category_value = request.query_params.get("category")

            query_cache_key = self.CACHE_KEY

            cached_data = cache.get(query_cache_key)
        
            if cached_data:
                if title_value:
                    cached_data = self.filter_in_cache(cached_data, "title", title_value)
                if category_value:
                    cached_data = self.filter_in_cache(cached_data, "category__name", category_value)
                return Response(
                    {
                        "source": "cache",
                        "status": "success",
                        "count": len(cached_data),
                        "data": cached_data,
                    },
                    status=status.HTTP_200_OK,
                )

            base_cache = cache.get(self.CACHE_KEY)
            if not base_cache:
                fakestore_data = self.fetch_from_fakestore()
                source_ids = [item["id"] for item in fakestore_data]

                existing_products = Products.objects.select_related("category").filter(
                    source_id__in=source_ids
                )
                existing_map = {p.source_id: p for p in existing_products}

                new_products = []
                update_products = []

                for item in fakestore_data:
                    category_obj, _ = Category.objects.get_or_create(
                        name=item["category"]
                    )

                    if item["id"] in existing_map:
                        product = existing_map[item["id"]]
                        if (
                            product.title != item["title"]
                            or product.price != item["price"]
                            or product.description != item["description"]
                            or product.rating != item["rating"]["rate"]
                            or product.count != item["rating"]["count"]
                        ):
                            product.title = item["title"]
                            product.price = item["price"]
                            product.description = item["description"]
                            product.rating = item["rating"]["rate"]
                            product.count = item["rating"]["count"]
                            product.image_url = item["image"]
                            product.category = category_obj
                            update_products.append(product)
                    else:
                        new_products.append(
                            Products(
                                title=item["title"],
                                source_id=item["id"],
                                price=item["price"],
                                description=item["description"],
                                rating=item["rating"]["rate"],
                                count=item["rating"]["count"],
                                image_url=item["image"],
                                category=category_obj,
                            )
                        )

                with transaction.atomic():
                    if new_products:
                        Products.objects.bulk_create(new_products, batch_size=100)
                    if update_products:
                        Products.objects.bulk_update(
                            update_products,
                            fields=[
                                "title",
                                "price",
                                "description",
                                "rating",
                                "count",
                                "image_url",
                                "category",
                            ],
                            batch_size=100,
                        )

                base_cache = list(
                    Products.objects.values(
                        "id",
                        "title",
                        "source_id",
                        "price",
                        "description",
                        "rating",
                        "count",
                        "image_url",
                        "category__name",
                    )
                )

                cache.set(self.CACHE_KEY, base_cache, self.CACHE_TTL)

            # Get cached data and aplly filters
            data = base_cache

            if title_value:
                data = [
                    item for item in data
                    if title_value.lower() in (item["description"] or "").lower()
                ]

            if category_value:
                data = [
                    item for item in data
                    if item["category__name"].lower() == category_value.lower()
                ]


            return Response(
                {
                    "source": "db/cache",
                    "status": "success",
                    "count": len(data),
                    "data": data,
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {
                    "message": str(e),
                    "status": "error",
                    "traceback": traceback.format_exc(),
                },
                status=status.HTTP_417_EXPECTATION_FAILED,
            )

class UpdateProduct(APIView):
    permission_classes = [IsAuthenticated]


    def update_product_in_cache(self, product):
        base_cache = cache.get("all_products")
        if not base_cache:
            return

        for item in base_cache:
            if str(item["id"]) == str(product.id):
                item.update({
                    "title": product.title,
                    "price": product.price,
                    "description": product.description,
                    "rating": product.rating,
                    "count": product.count,
                    "image_url": product.image_url,
                    "category__name": product.category.name,
                })
                break

        cache.set("all_products", base_cache, 600)

    def post(self, request, id):
        
        """
        Get a product by filter update the data in the tables based on the payload and update the data in cache and retun a success message
        """
        try:
            try:
                product = Products.objects.get(id=id)
            except (Products.DoesNotExist, Products.MultipleObjectsReturned):
                return Response(
                {
                    "message":"Product doesnot exists or multple prodcut exists with same id",
                    "status": "error",
                },
                status=status.HTTP_401_UNAUTHORIZED,
                )
            category = request.data.get('category')
            if category:
                category_obj, _ = Category.objects.get_or_create(
                                category
                            )
                category = category_obj
                product.category = category_obj
            product.title = request.data.get("title", product.title)
            product.price = request.data.get("price", product.price)
            product.description = request.data.get("description", product.description)
            product.image_url = request.data.get("image_url", product.image_url)
            product.rating = request.data.get("rating", product.rating)
            product.count = request.data.get("count", product.count)

            product.save()

            self.update_product_in_cache(product)

            return Response(
                {
                    "status": "success",
                    "message": "Product updated"
                },
                status=status.HTTP_200_OK
            )
        
        except Exception as e:
            return Response(
                {
                    "message": str(e),
                    "status": "error",
                    "traceback": traceback.format_exc(),
                },
                status=status.HTTP_417_EXPECTATION_FAILED,
            )
