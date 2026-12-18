"""Branded transactional mail; caller content is escaped by default."""
import os
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils.html import escape, strip_tags, urlize
from urllib.parse import urlsplit

def image_url(name):
    value = os.getenv(name,'')
    return value if urlsplit(value).scheme == 'https' and urlsplit(value).netloc else ''

def send_email(to, subject, body, html=None):
    plain = body or strip_tags(html or '')
    logo, cover = image_url('EMAIL_LOGO_URL'), image_url('EMAIL_COVER_URL')
    brand = f'<img src="{escape(logo)}" width="64" alt="BuildLedger" style="display:block;margin-bottom:12px">' if logo else ''
    banner = f'<img src="{escape(cover)}" width="560" alt="BuildLedger" style="display:block;width:100%;max-width:560px;height:auto">' if cover else ''
    content = str(urlize(escape(plain), autoescape=False)).replace('\n','<br>')
    template = f'''<!doctype html><html><body style="margin:0;background:#f1f5f9;font-family:Arial,sans-serif;color:#172033"><table role="presentation" width="100%" cellspacing="0" cellpadding="16"><tr><td align="center"><table role="presentation" width="100%" style="max-width:560px;background:#fff;border-radius:12px" cellspacing="0" cellpadding="24"><tr><td style="background:#142b40;color:white">{brand}<strong style="font-size:24px">BuildLedger</strong></td></tr><tr><td style="padding:0">{banner}</td></tr><tr><td><h1 style="font-size:22px">{escape(subject)}</h1><div style="font-size:16px;line-height:1.7">{content}</div></td></tr><tr><td style="background:#f8fafc;font-size:13px;color:#475569">BuildLedger · Transactional account notification<br>Never share verification codes or passwords.</td></tr></table></td></tr></table></body></html>'''
    message = EmailMultiAlternatives(subject, plain, settings.DEFAULT_FROM_EMAIL, [to], bcc=[settings.EMAIL_HOST_USER] if settings.EMAIL_HOST_USER else None,)
    message.attach_alternative(template,'text/html')
    return message.send(fail_silently=False)
