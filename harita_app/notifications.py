import logging
from smtplib import SMTPException

from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_notification(subject, body, recipients):
    if not recipients:
        return False
    try:
        return bool(send_mail(subject, body, None, recipients))
    except (OSError, SMTPException, ValueError):
        logger.warning("An application email could not be sent.")
        return False
