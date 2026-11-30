from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

def seed(apps, schema_editor):
    for months, price in [(1,6000),(3,15000),(6,34000),(9,52000),(12,70000)]:
        apps.get_model('billing','Plan').objects.get_or_create(months=months, defaults={'price':price})

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Plan', fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('months',models.PositiveSmallIntegerField(unique=True)),('price',models.PositiveIntegerField(help_text='Price in paise')),('offer_price',models.PositiveIntegerField(null=True,blank=True)),('enabled',models.BooleanField(default=True))]),
        migrations.CreateModel(name='Entitlement', fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('expires',models.DateTimeField()),('user',models.OneToOneField(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.CASCADE))]),
        migrations.CreateModel(name='Payment', fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('months',models.PositiveSmallIntegerField()),('amount',models.PositiveIntegerField()),('order_id',models.CharField(max_length=100,unique=True)),('payment_id',models.CharField(max_length=100,unique=True,null=True)),('created',models.DateTimeField(auto_now_add=True)),('paid',models.DateTimeField(null=True)),('failed',models.BooleanField(default=False)),('user',models.ForeignKey(to=settings.AUTH_USER_MODEL,on_delete=django.db.models.deletion.PROTECT))]),
        migrations.RunPython(seed,migrations.RunPython.noop),
    ]
