from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, Q
from django.utils import timezone
from apps.sales.models import Sale
from apps.inventory.models import StockBatch, StockAlert
from apps.products.models import Product

@login_required
def dashboard(request):
    today = timezone.now().date()
    
    # Today's sales
    today_sales = Sale.objects.filter(sale_date__date=today)
    today_total = today_sales.aggregate(Sum('total'))['total__sum'] or 0
    today_count = today_sales.count()
    
    # Low stock alerts
    low_stock_alerts = StockAlert.objects.filter(is_resolved=False).select_related('product', 'branch')[:10]
    low_stock_count = StockAlert.objects.filter(is_resolved=False).count()
    
    # Expiring soon (next 30 days)
    expiring_soon = StockBatch.objects.filter(
        expiry_date__gte=today,
        expiry_date__lte=today + timezone.timedelta(days=30),
        quantity__gt=0,
        is_active=True
    ).select_related('product', 'branch').order_by('expiry_date')[:10]
    
    # Top products
    top_products = Product.objects.filter(is_active=True).order_by('-selling_price')[:10]
    
    # Branch filter for non-owner users
    if request.user.is_owner:
        branch_sales = Sale.objects.filter(sale_date__date=today).values('branch__name').annotate(
            total=Sum('total'), count=Count('id')
        )
    else:
        branch_sales = Sale.objects.filter(
            sale_date__date=today, branch=request.user.branch
        ).values('branch__name').annotate(total=Sum('total'), count=Count('id'))
    
    context = {
        'today_total': today_total,
        'today_count': today_count,
        'low_stock_count': low_stock_count,
        'low_stock_alerts': low_stock_alerts,
        'expiring_soon': expiring_soon,
        'top_products': top_products,
        'branch_sales': branch_sales,
    }
    return render(request, 'core/dashboard.html', context)
