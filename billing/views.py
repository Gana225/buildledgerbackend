import os, json, uuid, secrets
from django.db import transaction
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from django.core.cache import cache
from django.utils import timezone
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle
from rest_framework.response import Response
from .models import Plan, Payment, Entitlement
from .services import gateway, signature, activate, notify
from mail_service.service import send_email

class BillingThrottle(UserRateThrottle):
    rate = '10/min'

@api_view(['GET'])
def status(request):
    expiry = Entitlement.objects.filter(user=request.user).values_list('expires',flat=True).first()
    return Response({'expires':expiry,'active':bool(expiry and expiry>timezone.now()),'plans':list(Plan.objects.filter(enabled=True).order_by('months').values())})

@api_view(['POST'])
@throttle_classes([BillingThrottle])
def order(request):
    try:
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            if Entitlement.objects.filter(user=request.user, expires__gt=timezone.now()).exists():
                return Response({'detail':'Your current subscription must expire before purchasing another plan.'},status=409)
            pending=Payment.objects.filter(user=request.user,paid__isnull=True).order_by('-created').first()
            if pending:
                return Response({'detail':'An existing order must be resolved first. Resume the existing checkout.', 'order_id':pending.order_id,'amount':pending.amount,'key':os.environ['RAZORPAY_KEY_ID']},status=409)
            return create_order(request)
    except Exception:
        return Response({'detail':'Unable to create payment order.'},status=503)

def create_order(request):
    try:
        plan = Plan.objects.get(pk=request.data.get('plan'),enabled=True)
        amount = plan.offer_price or plan.price
        if amount < 100: raise ValueError()
        result = gateway('POST','orders',json={'amount':amount,'currency':'INR','receipt':uuid.uuid4().hex})
        Payment.objects.create(user=request.user,months=plan.months,amount=amount,order_id=result['id'])
        transaction.on_commit(lambda: notify(request.user.email,'BuildLedger payment initiated','Your checkout is awaiting payment. Reference: '+result['id']))
        return Response({'order_id':result['id'],'amount':amount,'key':os.environ['RAZORPAY_KEY_ID']})
    except Exception: return Response({'detail':'Unable to create payment order.'},status=400)

@api_view(['POST'])
@throttle_classes([BillingThrottle])
def verify(request):
    try:
        oid = request.data['razorpay_order_id']; pid = request.data['razorpay_payment_id']
        import re
        if not re.fullmatch(r'pay_[A-Za-z0-9]+',str(pid)): raise ValueError()
        Payment.objects.get(order_id=oid,user=request.user)
        if not signature(os.environ['RAZORPAY_KEY_SECRET'],f'{oid}|{pid}'.encode(),request.data['razorpay_signature']): raise ValueError()
        activate(oid,gateway('GET','payments/'+pid))
        return Response({'detail':'Payment verified.'})
    except Exception: return Response({'detail':'Payment not verified yet. Check your subscription shortly.'},status=400)

@csrf_exempt
def webhook(request):
    if request.method != 'POST': return HttpResponse(status=405)
    if not signature(os.environ.get('RAZORPAY_WEBHOOK_SECRET') or secrets.token_hex(32),request.body,request.headers.get('X-Razorpay-Signature','')): return HttpResponse(status=403)
    try:
        data=json.loads(request.body)
        if data.get('event') not in ('payment.captured','payment.failed'): return HttpResponse(status=200)
        entity=data['payload']['payment']['entity']; oid=entity['order_id']
        if not Payment.objects.filter(order_id=oid).exists(): return HttpResponse(status=200)
        if data['event']=='payment.captured': activate(oid,entity)
        elif data['event']=='payment.failed':
            with transaction.atomic():
                p=Payment.objects.select_for_update().get(order_id=oid)
                if not p.paid and not p.failed:
                    p.failed=True; p.save(update_fields=['failed'])
                    transaction.on_commit(lambda: notify(p.user.email,'BuildLedger payment unsuccessful','Your payment was unsuccessful. No subscription extension has been applied. Please try again from BuildLedger.'))
        return HttpResponse(status=200)
    except Exception: return HttpResponse(status=500)

def owner(request):
    return request.user.is_superuser and request.user.email.lower()==os.environ.get('BILLING_OWNER_EMAIL','').lower() and bool(os.environ.get('BILLING_OWNER_EMAIL'))

@api_view(['GET','POST'])
@throttle_classes([BillingThrottle])
def control(request):
    if not owner(request): return Response(status=404)
    key=f'billing-owner:{request.user.pk}:{request.user.token_version}'
    if request.method=='POST' and request.data.get('action')=='logout':
        cache.delete_many([key+':verified',key+':otp',key+':attempts'])
        return Response({'detail':'Owner session ended'})
    if request.method=='GET':
        if not cache.get(key+':verified'): return Response({'detail':'OTP required'},status=403)
        cache.touch(key+':verified',900)
        users=get_user_model().objects.all(); paid=Payment.objects.filter(paid__isnull=False)
        return Response({'users':users.count(),'active':Entitlement.objects.filter(expires__gt=timezone.now()).count(),'gross_paise':paid.aggregate(total=Sum('amount'))['total'] or 0,'monthly_users':list(users.annotate(month=TruncMonth('created_at')).values('month').annotate(count=Count('id')).order_by('month')),'monthly_revenue':list(paid.annotate(month=TruncMonth('paid')).values('month').annotate(total=Sum('amount')).order_by('month')),'plans':list(Plan.objects.order_by('months').values())})
    action=request.data.get('action')
    if action=='send':
        if cache.get(key+':verified'): return Response({'detail':'Already verified'})
        if not cache.add(key+':cooldown',True,60): return Response(status=429)
        code=f'{secrets.randbelow(1000000):06d}'
        cache.set(key+':otp',make_password(code),300); cache.set(key+':attempts',0,300)
        send_email(request.user.email,'BuildLedger owner verification',f'Your verification code is {code}. Valid for five minutes.')
        return Response({'detail':'Code sent'})
    if action=='verify':
        hashed=cache.get(key+':otp')
        if not hashed or cache.get(key+':attempts') is None or cache.incr(key+':attempts')>5 or not check_password(str(request.data.get('otp','')),hashed): return Response({'detail':'Invalid code'},status=400)
        cache.delete(key+':otp'); cache.set(key+':verified',True,900)
        return Response({'detail':'Verified'})
    if action=='price' and cache.get(key+':verified'):
        try:
            price=int(request.data['price']); offer=request.data.get('offer_price'); offer=int(offer) if offer else None
            if price<100 or price>100000000 or (offer is not None and not 100<=offer<=price): raise ValueError()
            Plan.objects.filter(pk=request.data['id']).update(price=price,offer_price=offer)
            cache.touch(key+':verified',900)
            return Response({'detail':'Price updated.'})
        except Exception: return Response(status=400)
    return Response(status=403)

@api_view(['POST'])
@throttle_classes([BillingThrottle])
def reconcile(request):
    payment = Payment.objects.filter(user=request.user,order_id=request.data.get('order_id')).first()
    if not payment: return Response({'detail':'Order not found'},status=404)
    try:
        from .services import reconcile_order
        reconcile_order(payment)
        payment.refresh_from_db()
        return Response({'paid':bool(payment.paid),'failed':payment.failed,'review_required':payment.review_required,'order_id':payment.order_id})
    except Exception:
        return Response({'detail':'Payment status temporarily unavailable. Please retry.'},status=503)


def auto(request):
    return HttpResponse("cicd integrated")