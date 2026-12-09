"""Connectors: how each mailbox sends (Telnyx or SMTP) and receives (Telnyx or IMAP)."""
from .base import Candidate, ConnectorError, InboundAttachment, InboundMessage, SendResult


def send(email_obj) -> SendResult:
    from . import smtp, telnyx
    senders = {'telnyx': telnyx.send, 'smtp': smtp.send}
    return senders[email_obj.mailbox.sending](email_obj)


def fetch_new(mailbox):
    from . import imap, telnyx
    receivers = {'telnyx': telnyx.fetch_new, 'imap': imap.fetch_new}
    receiver = receivers.get(mailbox.receiving)
    return receiver(mailbox) if receiver else iter(())


def can_forward_as_received(email_obj) -> bool:
    """Telnyx forwards a received email itself, as it came; other mailboxes send a copy."""
    return (email_obj.mailbox.receiving == 'telnyx' and bool(email_obj.provider_id)
            and not email_obj.provider_id.startswith('imap:'))


__all__ = [
    'Candidate', 'ConnectorError', 'InboundAttachment', 'InboundMessage', 'SendResult',
    'can_forward_as_received', 'fetch_new', 'send',
]
