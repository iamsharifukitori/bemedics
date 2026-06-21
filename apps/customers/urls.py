from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    path('', views.customer_list, name='customer_list'),
    path('create/', views.customer_create, name='customer_create'),
    path('<int:pk>/edit/', views.customer_edit, name='customer_edit'),
    path('<int:pk>/payments/', views.customer_payments, name='customer_payments'),
    path('<int:pk>/invoices/', views.customer_invoices, name='customer_invoices'),
]
