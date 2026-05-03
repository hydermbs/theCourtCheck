"""Helpers for MongoDB connection strings."""

from __future__ import annotations

from urllib.parse import quote_plus, unquote

_MONGO_PREFIXES = ("mongodb+srv://", "mongodb://")


def normalize_mongodb_uri(uri: str) -> str:
    """Re-encode ``username:password`` in a ``mongodb://`` or ``mongodb+srv://`` URI.

    PyMongo rejects userinfo that contains raw RFC 3986 reserved characters
    (for example ``@``, ``:``, ``/``, ``#`` in the password). Paste-style URIs
    from dashboards often omit encoding; this applies ``quote_plus`` after
    ``unquote`` so values that are already percent-encoded stay correct.

    Splits credentials from the host using the **last** ``@`` in the segment
    after ``://``, so passwords may contain ``/`` or ``@`` when the host part
    does not also contain ``@`` (typical Atlas hostnames).

    If username and password both contain ``@``, use a pre-encoded URI or
    separate connection options.
    """
    lower = uri.lower()
    prefix: str | None = None
    for p in _MONGO_PREFIXES:
        if lower.startswith(p):
            prefix = uri[: len(p)]
            rest = uri[len(p) :]
            break
    if prefix is None or "@" not in rest:
        return uri
    userinfo, hostpart = rest.rsplit("@", 1)
    if ":" not in userinfo:
        encoded = quote_plus(unquote(userinfo))
        return f"{prefix}{encoded}@{hostpart}"
    username, _, password = userinfo.partition(":")
    u = quote_plus(unquote(username))
    p = quote_plus(unquote(password))
    return f"{prefix}{u}:{p}@{hostpart}"
