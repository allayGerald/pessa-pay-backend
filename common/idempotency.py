from django.apps import apps
from rest_framework.response import Response


class IdempotencyMixin:
    """Replay-safe POST handling for money-moving endpoints.

    Clients send an ``idempotency_key``; a stored response is replayed on
    retries so a transaction is never executed twice.
    """

    idempotency_field = "idempotency_key"

    def _record_model(self):
        return apps.get_model("transactions", "IdempotencyRecord")

    def get_idempotency_key(self, request):
        return request.data.get(self.idempotency_field)

    def replay_or_none(self, request):
        key = self.get_idempotency_key(request)
        if not key:
            return None
        record = self._record_model().objects.filter(user=request.user, key=key).first()
        if record:
            return Response(record.response_body, status=record.status_code)
        return None

    def store_idempotent_response(self, request, data, status_code):
        key = self.get_idempotency_key(request)
        if not key:
            return
        self._record_model().objects.get_or_create(
            user=request.user,
            key=key,
            defaults={"response_body": data, "status_code": status_code},
        )
