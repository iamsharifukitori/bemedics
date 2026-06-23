from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('create/', views.product_create, name='product_create'),
    path('<int:pk>/', views.product_detail, name='product_detail'),
    path('<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('search/', views.product_search, name='product_search'),
        path('brands/', views.brand_list, name='brand_list'),
    path('brands/create/', views.brand_create, name='brand_create'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('manufacturers/', views.manufacturer_list, name='manufacturer_list'),
    path('export-csv/', views.product_export_csv, name='product_export_csv'),
    path('import-csv/', views.product_import_csv, name='product_import_csv'),
    path('<int:pk>/unit-info/', views.product_unit_info, name='product_unit_info'),
]
