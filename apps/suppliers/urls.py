from django.urls import path
from . import views

app_name = 'suppliers'

urlpatterns = [
    path('', views.supplier_list, name='supplier_list'),
    path('create/', views.supplier_create, name='supplier_create'),
    path('<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),
    path('<int:pk>/payments/', views.supplier_payments, name='supplier_payments'),
    path('<int:pk>/toggle/', views.supplier_toggle_active, name='supplier_toggle_active'),
]
