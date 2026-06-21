from django.utils import timezone
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class EnvelopePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "per_page"
    max_page_size = 100

    def get_paginated_response(self, data):
        response = Response(data)
        response._pagination_meta = {
            "page": self.page.number,
            "per_page": self.get_page_size(self.request) or self.page_size,
            "total": self.page.paginator.count,
            "timestamp": timezone.now().isoformat(),
        }
        return response
