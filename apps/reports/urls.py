from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('daily/', views.daily_sales, name='daily_sales'),
    path('weekly/', views.weekly_sales, name='weekly_sales'),
    path('monthly/', views.monthly_sales, name='monthly_sales'),
    path('profit-loss/', views.profit_loss, name='profit_loss'),
    path('best-sellers/', views.best_sellers, name='best_sellers'),
    path('expiring/', views.expiring_drugs, name='expiring_drugs'),
    path('valuation/', views.stock_valuation, name='stock_valuation'),
]
