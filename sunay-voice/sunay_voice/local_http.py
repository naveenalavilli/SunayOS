"""HTTP transport for requests that must stay on this computer."""
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def loopback_opener(url: str):
    endpoint = urlsplit(url)
    if (endpoint.scheme not in {"http", "https"}
            or endpoint.hostname not in {"127.0.0.1", "::1"}
            or endpoint.username is not None):
        raise ValueError("a local endpoint on 127.0.0.1 or ::1 is required")
    return build_opener(ProxyHandler({}), _NoRedirects()).open
