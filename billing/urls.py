from django.urls import path
from . import views
urlpatterns=[path('status/',views.status),
             path('order/',views.order),
             path('verify/',views.verify),
             path('reconcile/',views.reconcile),
             path('webhook/',views.webhook),
             path('owner/',views.control),
             path('cicd/', views.auto)]
