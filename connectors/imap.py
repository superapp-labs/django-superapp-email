"""Receives the unread messages of the mailbox's IMAP INBOX (fetching them marks them read there)."""
import email
import email.policy
import imaplib

from ..models import Connection
from ..services import mime
from .base import Candidate, ConnectorError

TIMEOUT = 30


def _connect(mailbox) -> imaplib.IMAP4:
    if not (mailbox.imap_server and mailbox.imap_username):
        raise ConnectorError(f'{mailbox.email} has no IMAP server')
    if mailbox.imap_connection_type == Connection.SSL:
        client = imaplib.IMAP4_SSL(mailbox.imap_server, mailbox.imap_port, timeout=TIMEOUT)
    else:
        client = imaplib.IMAP4(mailbox.imap_server, mailbox.imap_port, timeout=TIMEOUT)
        if mailbox.imap_connection_type == Connection.TLS:
            client.starttls()
    client.login(mailbox.imap_username, mailbox.imap_password)
    return client


def _message_id(raw: bytes) -> str:
    headers = email.message_from_bytes(raw.split(b'\r\n\r\n', 1)[0], policy=email.policy.default)
    return str(headers.get('Message-ID', '')).strip()


def fetch_new(mailbox):
    client = _connect(mailbox)
    try:
        client.select('INBOX')
        status, data = client.search(None, 'UNSEEN')
        if status != 'OK':
            raise ConnectorError(f'IMAP search failed: {status}')
        for number in data[0].split():
            status, parts = client.fetch(number, '(RFC822)')
            if status != 'OK' or not parts or not isinstance(parts[0], tuple):
                continue
            raw = parts[0][1]
            if len(raw) > mime.MAX_RAW_BYTES:
                continue
            provider_id = f'imap:{_message_id(raw) or number.decode()}'[:64]
            yield Candidate(provider_id=provider_id, load=lambda raw=raw, pid=provider_id: _loaded(raw, pid))
    finally:
        try:
            client.logout()
        except (imaplib.IMAP4.error, OSError):
            pass


def _loaded(raw: bytes, provider_id: str):
    message = mime.parse(raw)
    message.provider_id = provider_id
    return message
