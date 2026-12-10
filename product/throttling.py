"""Best-effort fixed-window throttling for session authentication POSTs."""
from functools import wraps
from hashlib import sha256
from time import time

from django.core.cache import cache
from django.shortcuts import render


def throttle_auth(*, scope, limit, window):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method != 'POST':
                return view(request, *args, **kwargs)
            # REMOTE_ADDR is provided by the server, unlike client-controlled
            # forwarded headers. A proxy may make multiple users share this key.
            address = request.META.get('REMOTE_ADDR', '')
            identity = sha256(address.encode()).hexdigest()
            now = int(time())
            remaining = window - now % window
            key = f'storefront-auth:{scope}:{identity}:{now // window}'
            if cache.add(key, 1, timeout=remaining):
                count = 1
            else:
                try:
                    count = cache.incr(key)
                except ValueError:
                    # The window's key expired between add and increment.
                    cache.add(key, 1, timeout=remaining)
                    count = 1
            if count > limit:
                response = render(request, 'registration/throttled.html', status=429)
                response['Retry-After'] = str(remaining)
                response['Cache-Control'] = 'no-store'
                return response
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
