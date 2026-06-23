from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('pos/', views.pos, name='pos'),
    path('pos/load-product/', views.pos_load_product, name='pos_load_product'),
    path('pos/complete/', views.pos_complete_sale, name='pos_complete_sale'),
    path('', views.sale_list, name='sale_list'),
    path('<int:pk>/', views.sale_detail, name='sale_detail'),
    path('<int:pk>/edit/', views.sale_edit, name='sale_edit'),
    path('<int:pk>/delete/', views.sale_delete, name='sale_delete'),
    path('<int:pk>/receipt/', views.sale_receipt, name='sale_receipt'),
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/create/', views.invoice_create, name='invoice_create'),
    path('invoices/<int:pk>/', views.invoice_detail, name='invoice_detail'),
    path('invoices/<int:pk>/print/', views.invoice_print, name='invoice_print'),
    path('invoices/<int:pk>/proforma/', views.proforma_print, name='proforma_print'),
    path('quick-sale/', views.quick_sale, name='quick_sale'),
    path('quick-sale/load-product/', views.quick_sale_load_product, name='quick_sale_load_product'),
    path('quick-sale/complete/', views.quick_sale_complete, name='quick_sale_complete'),
]
