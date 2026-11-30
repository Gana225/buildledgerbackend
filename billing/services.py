import calendar, hashlib, hmac, os, logging
from zoneinfo import ZoneInfo
import requests
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Payment, Entitlement
from mail_service.service import send_email

log = logging.getLogger(__name__)
def add_months(value, months):
    value = value.astimezone(ZoneInfo('Asia/Kolkata'))
    year, month = divmod(value.year * 12 + value.month - 1 + months, 12)
    return value.replace(year=year, month=month+1, day=min(value.day, calendar.monthrange(year,month+1)[1]))

def gateway(method, path, **kwargs):
    response = requests.request(method, 'https://api.razorpay.com/v1/'+path, auth=(os.environ['RAZORPAY_KEY_ID'],os.environ['RAZORPAY_KEY_SECRET']), timeout=12, **kwargs)
    response.raise_for_status()
    return response.json()

def signature(secret, message, supplied):
    return hmac.compare_digest(hmac.new(secret.encode(),message,hashlib.sha256).hexdigest(), str(supplied))

def notify(email, subject, body):
    try: send_email(email, subject, body)
    except Exception: log.exception('Billing email delivery failed')

@transaction.atomic
def activate(order_id, entity):
    user_id = Payment.objects.values_list("user_id",flat=True).get(order_id=order_id)
    get_user_model().objects.select_for_update().get(pk=user_id)
    payment = Payment.objects.select_for_update().get(order_id=order_id)
    if entity.get('order_id') != order_id or entity.get('amount') != payment.amount or entity.get('currency') != 'INR' or entity.get('status') != 'captured':
        raise ValueError('Payment mismatch or not captured')
    if payment.paid:
        if payment.payment_id != entity['id']: raise ValueError('Order already paid')
        return
    get_user_model().objects.select_for_update().get(pk=payment.user_id)
    now = timezone.now()
    entitlement, _ = Entitlement.objects.get_or_create(user=payment.user, defaults={'expires':now})
    if entitlement.expires > now:
        payment.payment_id = entity['id']; payment.paid = now; payment.failed = False
        payment.review_required = True
        payment.save(update_fields=['payment_id','paid','failed','review_required'])
        transaction.on_commit(lambda: notify(payment.user.email,'BuildLedger payment under review','We received your payment while another plan is active. Your payment is recorded; contact support for resolution. Reference: '+entity['id']))
        return
    entitlement.expires = add_months(now,payment.months)
    entitlement.save(update_fields=['expires'])
    payment.payment_id = entity['id']; payment.paid = now; payment.failed = False; payment.save(update_fields=['payment_id','paid','failed'])
    transaction.on_commit(lambda: notify(payment.user.email,'BuildLedger payment successful',f'Payment of INR {payment.amount/100:.2f} received. Access valid until {entitlement.expires.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y %I:%M %p")}. Reference: {payment.payment_id}'))


def reconcile_order(payment):
    result = gateway('GET','orders/'+payment.order_id+'/payments')
    for entity in result.get('items',[]):
        if entity.get('status') == 'captured':
            activate(payment.order_id,entity)
