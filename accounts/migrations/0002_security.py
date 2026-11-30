from django.db import migrations, models
from django.db.models.functions import Lower

class Migration(migrations.Migration):
    dependencies = [('accounts', '0001_initial')]
    operations = [
        migrations.AddField(model_name='user', name='token_version', field=models.PositiveIntegerField(default=0)),
        migrations.AddConstraint(model_name='user', constraint=models.UniqueConstraint(Lower('email'), name='accounts_user_email_ci_unique')),
        migrations.CreateModel(name='SocialIdentity', fields=[('id', models.BigAutoField(primary_key=True, serialize=False)), ('provider', models.CharField(max_length=20)), ('subject', models.CharField(max_length=255)), ('user', models.ForeignKey(on_delete=models.CASCADE, related_name='social_identities', to='accounts.user'))], options={'constraints':[models.UniqueConstraint(fields=['provider','subject'], name='unique_social_subject')]}),
    ]
