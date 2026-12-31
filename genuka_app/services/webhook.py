"""Checks and reads the webhooks sent by Genuka."""
import hashlib
import hmac
import json
import re

from django.conf import settings

# Genuka signs {"event":…,"entity":…} and appends the signature as the last key.
SIGNATURE_TAIL = re.compile(rb',"signature":"([0-9a-f]{64})"\}\s*\Z')


def read_signed_webhook(raw_body: bytes) -> dict | None:
    """
    Return the webhook as type, data and company_id, or None when Genuka did
    not sign it. The raw body is checked, never a re-encoded one.
    """
    secret = settings.GENUKA_CLIENT_SECRET
    match = SIGNATURE_TAIL.search(raw_body)
    if not secret or not match:
        return None

    signed = raw_body[:match.start()] + b'}'
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, match.group(1).decode()):
        return None

    body = json.loads(raw_body)
    event_type = body.get('event') or ''
    data = body.get('entity') or {}
    company_id = body.get('company_id') or data.get('company_id')
    if not company_id and event_type.startswith('company.'):
        company_id = data.get('id')
    return {'type': event_type, 'data': data, 'company_id': company_id}
