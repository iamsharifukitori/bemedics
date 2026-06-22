from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, Q, DecimalField
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.core.cache import cache
from datetime import timedelta
from apps.sales.models import Sale, SaleItem
from apps.inventory.models import StockBatch, StockAlert
from apps.products.models import Product


def get_branch_filter(user):
    """Get branch filter dict based on user role."""
    if user.is_owner:
        return {}
    return {'branch': user.branch}


@login_required
def dashboard(request):
    today = timezone.now().date()
    branch_filter = get_branch_filter(request.user)
    cache_key = f'dashboard_stats_{request.user.id}_{today.isoformat()}'
    
    # Try cached stats first (20 second cache for near-real-time)
    context = cache.get(cache_key)
    if context and False:  # Disabled cache for development - set to True to enable
        pass
    
    if not context:
        # --- TODAY'S SALES ---
        today_sales = Sale.objects.filter(sale_date__date=today, **branch_filter)
        today_total = today_sales.aggregate(total=Sum('total'))['total'] or 0
        today_count = today_sales.count()
        
        # --- TODAY'S PROFIT (COGS-based) ---
        today_items = SaleItem.objects.filter(sale__in=today_sales).select_related('batch')
        today_cogs = sum(item.quantity * item.batch.purchase_price for item in today_items)
        today_discounts = today_sales.aggregate(d=Sum('discount'))['d'] or 0
        today_profit = today_total - today_cogs
        today_profit_margin = (today_profit / today_total * 100) if today_total > 0 else 0
        
        # --- MOST SOLD PRODUCTS (last 30 days) ---
        thirty_days_ago = today - timedelta(days=30)
        
        if branch_filter:
            recent_items = SaleItem.objects.filter(
                sale__sale_date__date__gte=thirty_days_ago,
                sale__branch=branch_filter['branch']
            )
        else:
            recent_items = SaleItem.objects.filter(
                sale__sale_date__date__gte=thirty_days_ago
            )
        
        most_sold = recent_items.values(
            'product__name', 'product__id'
        ).annotate(
            total_qty=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'), output_field=DecimalField())
        ).order_by('-total_qty')[:5]
        
        least_sold = recent_items.values(
            'product__name', 'product__id'
        ).annotate(
            total_qty=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'), output_field=DecimalField())
        ).order_by('total_qty')[:5]
        
        # --- MOST PROFITABLE PRODUCTS (last 30 days) ---
        all_items_for_profit = recent_items.select_related('batch', 'product')
        product_profits = {}
        for item in all_items_for_profit:
            pid = item.product.id
            if pid not in product_profits:
                product_profits[pid] = {
                    'name': item.product.name,
                    'qty': 0,
                    'revenue': 0,
                    'cogs': 0,
                }
            product_profits[pid]['qty'] += item.quantity
            product_profits[pid]['revenue'] += item.quantity * item.price
            product_profits[pid]['cogs'] += item.quantity * item.batch.purchase_price
        
        # Calculate profit and sort
        profitable = []
        for pid, data in product_profits.items():
            profit = float(data['revenue'] - data['cogs'])
            profitable.append({
                'name': data['name'],
                'qty': data['qty'],
                'revenue': data['revenue'],
                'cogs': data['cogs'],
                'profit': profit,
            })
        profitable.sort(key=lambda x: x['profit'], reverse=True)
        most_profitable = profitable[:5]
        
        # --- LOW STOCK ALERTS ---
        low_stock_alerts = StockAlert.objects.filter(
            is_resolved=False, **branch_filter
        ).select_related('product', 'branch')[:10]
        low_stock_count = StockAlert.objects.filter(is_resolved=False, **branch_filter).count()
        
        # --- EXPIRING SOON ---
        expiring_soon = StockBatch.objects.filter(
            expiry_date__gte=today,
            expiry_date__lte=today + timezone.timedelta(days=30),
            quantity__gt=0,
            is_active=True,
            **branch_filter
        ).select_related('product', 'branch').order_by('expiry_date')[:10]
        
        # --- EXPIRED BATCHES (for alert modal) ---
        expired_batches = StockBatch.objects.filter(
            expiry_date__lt=today,
            quantity__gt=0,
            is_active=True,
            **branch_filter
        ).select_related('product', 'branch').order_by('expiry_date')[:10]
        expired_count = StockBatch.objects.filter(
            expiry_date__lt=today, quantity__gt=0, is_active=True, **branch_filter
        ).count()
        
        # --- BRANCH SALES TODAY (owner only) ---
        if request.user.is_owner:
            branch_sales = Sale.objects.filter(sale_date__date=today).values(
                'branch__name'
            ).annotate(total=Sum('total'), count=Count('id'))
        else:
            branch_sales = []
        
        context = {
            'today_total': today_total,
            'today_count': today_count,
            'today_profit': today_profit,
            'today_profit_margin': round(today_profit_margin, 1),
            'today_cogs': today_cogs,
            'low_stock_count': low_stock_count,
            'low_stock_alerts': low_stock_alerts,
            'expiring_soon': expiring_soon,
            'expired_batches': expired_batches,
            'expired_count': expired_count,
            'most_sold': most_sold,
            'least_sold': least_sold,
            'most_profitable': most_profitable,
            'branch_sales': branch_sales,
        }
        # Cache for 20 seconds
        cache.set(cache_key, context, 20)
    
    return render(request, 'core/dashboard.html', context)
