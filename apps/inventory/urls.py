from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.stock_list, name='stock_list'),
    path('batch/add/', views.batch_add, name='batch_add'),
    path('batch/<int:pk>/edit/', views.batch_edit, name='batch_edit'),
    path('alerts/', views.stock_alerts, name='stock_alerts'),
    path('alerts/<int:pk>/resolve/', views.resolve_alert, name='resolve_alert'),
    path('transfer/', views.stock_transfer, name='stock_transfer'),
    path('scan-add/', views.batch_add_by_barcode, name='batch_add_by_barcode'),
    path('api/lookup-barcode/', views.stock_lookup_by_barcode, name='lookup_barcode'),
    path('receive/', views.receive_stock, name='receive_stock'),
]

