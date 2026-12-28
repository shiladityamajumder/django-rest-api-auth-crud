from hashlib import sha256
from typing import Any

from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle


class EmailAddressThrottle(SimpleRateThrottle):
    """Limit messages sent to one address, so nobody can flood somebody else's inbox.

    The per-client limits do not cover this: an attacker can use many addresses.
    """

    scope = "email"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        email = request.data.get("email") if isinstance(request.data, dict) else None
        if not isinstance(email, str) or not email:
            return None  # validation will reject the request
        # Hashed to keep addresses out of the cache, and because cache keys have a maximum length.
        ident = sha256(email.strip().lower().encode(errors="replace")).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}
