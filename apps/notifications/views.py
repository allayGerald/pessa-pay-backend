from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.exceptions import DomainError

from .models import Notification
from .serializers import NotificationSerializer


class _ReadResultSerializer(serializers.Serializer):
    read = serializers.BooleanField()


class NotificationListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer
    pagination_class = None

    def get_queryset(self):
        return self.request.user.notifications.all()


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=_ReadResultSerializer, tags=["notifications"])
    def put(self, request, notification_id):
        notification = Notification.objects.filter(id=notification_id, user=request.user).first()
        if not notification:
            raise DomainError("Notification not found.", code="not_found", status_code=404)
        notification.read = True
        notification.save(update_fields=["read"])
        return Response({"read": True})
