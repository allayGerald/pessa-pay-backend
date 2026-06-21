from rest_framework.renderers import JSONRenderer


class EnvelopeJSONRenderer(JSONRenderer):
    """Wrap every successful response in {success, data, meta?}.

    Error responses are pre-formatted by ``envelope_exception_handler`` and
    flagged via ``response._envelope_done`` so they pass through untouched.
    Paginated responses attach ``response._pagination_meta``.
    """

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = (renderer_context or {}).get("response")

        if response is not None and getattr(response, "_envelope_done", False):
            return super().render(data, accepted_media_type, renderer_context)

        payload = {"success": True, "data": data}
        meta = getattr(response, "_pagination_meta", None)
        if meta is not None:
            payload["meta"] = meta

        return super().render(payload, accepted_media_type, renderer_context)
