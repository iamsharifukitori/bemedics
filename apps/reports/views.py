from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, Q, DecimalField
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth
from django.utils import timezone
from datetime import timedelta
from apps.sales.models import Sale, SaleItem
from apps.inventory.models import StockBatch
from apps.products.models import Product

def get_branch_filter(user):
    if user.is_owner:
        return {}
    return {'branch': user.branch}

@login_required
def daily_sales(request):
    today = timezone.now().date()
    branch_filter = get_branch_filter(request.user)
    
    sales = Sale.objects.filter(sale_date__date=today, **branch_filter)
    total = sales.aggregate(Sum('total'))['total__sum'] or 0
    count = sales.count()
    avg = total / count if count > 0 else 0
    
    cash = sum(s.payments.filter(method='cash').aggregate(Sum('amount'))['amount__sum'] or 0 for s in sales)
    mpesa = sum(s.payments.filter(method='mpesa').aggregate(Sum('amount'))['amount__sum'] or 0 for s in sales)
    card = sum(s.payments.filter(method='card').aggregate(Sum('amount'))['amount__sum'] or 0 for s in sales)
    
    return render(request, 'reports/daily_sales.html', {
        'sales': sales, 'total': total, 'count': count,
        'avg': avg, 'cash': cash, 'mpesa': mpesa, 'card': card,
        'today': today,
    })

@login_required
def weekly_sales(request):
    today = timezone.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    branch_filter = get_branch_filter(request.user)
    
    sales = Sale.objects.filter(
        sale_date__date__gte=start_of_week,
        sale_date__date__lte=today,
        **branch_filter
    )
    total = sales.aggregate(Sum('total'))['total__sum'] or 0
    count = sales.count()
    
    # Daily breakdown
    daily = sales.annotate(day=TruncDate('sale_date')).values('day').annotate(
        daily_total=Sum('total'), daily_count=Count('id')
    ).order_by('day')
    
    return render(request, 'reports/weekly_sales.html', {
        'total': total, 'count': count, 'daily': daily,
        'start': start_of_week, 'end': today,
    })

@login_required
def monthly_sales(request):
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    branch_filter = get_branch_filter(request.user)
    
    sales = Sale.objects.filter(
        sale_date__date__gte=start_of_month,
        sale_date__date__lte=today,
        **branch_filter
    )
    total = sales.aggregate(Sum('total'))['total__sum'] or 0
    count = sales.count()
    
    # Weekly breakdown
    weekly = sales.annotate(week=TruncWeek('sale_date')).values('week').annotate(
        weekly_total=Sum('total'), weekly_count=Count('id')
    ).order_by('week')
    
    # Payment method breakdown
    payments_method = sales.values('payments__method').annotate(
        total=Sum('payments__amount')
    ).order_by('-total')
    
    return render(request, 'reports/monthly_sales.html', {
        'total': total, 'count': count, 'weekly': weekly,
        'payments_method': payments_method,
        'month': today.strftime('%B %Y'),
    })

@login_required
def profit_loss(request):
    today = timezone.now().date()
    start_date = request.GET.get('start', (today - timedelta(days=30)).isoformat())
    end_date = request.GET.get('end', today.isoformat())
    period = request.GET.get('period', 'daily')
    branch_filter = get_branch_filter(request.user)
    
    sales = Sale.objects.filter(
        sale_date__date__gte=start_date,
        sale_date__date__lte=end_date,
        **branch_filter
    )
    
    total_revenue = sales.aggregate(Sum('total'))['total__sum'] or 0
    total_discounts = sales.aggregate(Sum('discount'))['discount__sum'] or 0
    total_count = sales.count()
    
    # Cost of goods sold
    sale_items = SaleItem.objects.filter(sale__in=sales).select_related('batch')
    total_cogs = sum(item.quantity * item.batch.purchase_price for item in sale_items)
    
    gross_profit = total_revenue - total_cogs
    profit_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
    
    # Period grouping for chart data
    if period == 'weekly':
        grouped_data = sales.annotate(
            period_group=TruncWeek('sale_date')
        ).values('period_group').annotate(
            revenue=Sum('total'),
            discounts=Sum('discount'),
            sale_count=Count('id')
        ).order_by('period_group')
    elif period == 'monthly':
        grouped_data = sales.annotate(
            period_group=TruncMonth('sale_date')
        ).values('period_group').annotate(
            revenue=Sum('total'),
            discounts=Sum('discount'),
            sale_count=Count('id')
        ).order_by('period_group')
    else:
        grouped_data = sales.annotate(
            period_group=TruncDate('sale_date')
        ).values('period_group').annotate(
            revenue=Sum('total'),
            discounts=Sum('discount'),
            sale_count=Count('id')
        ).order_by('period_group')
    
    # Append COGS and profit to grouped data
    item_by_period = {}
    for item in sale_items:
        d = item.sale.sale_date.date()
        if period == 'weekly':
            d = d - timedelta(days=d.weekday())
        elif period == 'monthly':
            d = d.replace(day=1)
        key = d.isoformat()
        if key not in item_by_period:
            item_by_period[key] = 0
        item_by_period[key] += item.quantity * item.batch.purchase_price
    
    chart_data = []
    for g in grouped_data:
        key = g['period_group']
        if key:
            key_str = key.isoformat() if hasattr(key, 'isoformat') else str(key)
        else:
            continue
        cogs = item_by_period.get(key_str, 0)
        rev = float(g['revenue'] or 0)
        chart_data.append({
            'label': key_str,
            'revenue': rev,
            'cogs': float(cogs),
            'profit': rev - float(cogs),
            'count': g['sale_count'],
        })
    
    # Category breakdown
    category_breakdown = sale_items.values(
        'product__subcategory__category__name'
    ).annotate(
        revenue=Sum(F('quantity') * F('price'), output_field=DecimalField()),
        cogs=Sum(F('quantity') * F('batch__purchase_price'), output_field=DecimalField()),
        qty=Sum('quantity')
    ).order_by('-revenue')
    
    for cat in category_breakdown:
        cat['profit'] = float(cat['revenue'] or 0) - float(cat['cogs'] or 0)
    
    return render(request, 'reports/profit_loss.html', {
        'total_revenue': total_revenue,
        'total_discounts': total_discounts,
        'total_cogs': total_cogs,
        'gross_profit': gross_profit,
        'profit_margin': profit_margin,
        'total_count': total_count,
        'period': period,
        'start_date': start_date,
        'end_date': end_date,
        'chart_data': chart_data,
        'category_breakdown': category_breakdown,
    })

@login_required
def best_sellers(request):
    branch_filter = get_branch_filter(request.user)
    
    if branch_filter:
        top_products = SaleItem.objects.filter(
            sale__branch=branch_filter['branch']
        ).values('product__name', 'product__barcode').annotate(
            total_qty=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'), output_field=DecimalField())
        ).order_by('-total_qty')[:20]
    else:
        top_products = SaleItem.objects.values(
            'product__name', 'product__barcode'
        ).annotate(
            total_qty=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'), output_field=DecimalField())
        ).order_by('-total_qty')[:20]
    
    return render(request, 'reports/best_sellers.html', {'top_products': top_products})

@login_required
def expiring_drugs(request):
    today = timezone.now().date()
    branch_filter = get_branch_filter(request.user)
    
    expiring = StockBatch.objects.filter(
        expiry_date__gte=today,
        expiry_date__lte=today + timedelta(days=60),
        quantity__gt=0,
        is_active=True,
        **branch_filter
    ).select_related('product', 'branch').order_by('expiry_date')
    
    expired = StockBatch.objects.filter(
        expiry_date__lt=today,
        quantity__gt=0,
        **branch_filter
    ).select_related('product', 'branch').order_by('expiry_date')
    
    return render(request, 'reports/expiring_drugs.html', {
        'expiring': expiring,
        'expired': expired,
        'today': today,
    })

@login_required
def stock_valuation(request):
    branch_filter = get_branch_filter(request.user)
    
    stocks = StockBatch.objects.filter(
        quantity__gt=0,
        is_active=True,
        **branch_filter
    ).select_related('product', 'branch')
    
    total_items = stocks.count()
    total_qty = stocks.aggregate(Sum('quantity'))['quantity__sum'] or 0
    
    valuation = 0
    for stock in stocks:
        valuation += stock.quantity * stock.purchase_price
    
    # Category breakdown
    categories = stocks.values(
        'product__subcategory__category__name'
    ).annotate(
        total_value=Sum(F('quantity') * F('purchase_price'), output_field=DecimalField()),
        total_qty=Sum('quantity')
    ).order_by('-total_value')
    
    return render(request, 'reports/stock_valuation.html', {
        'total_items': total_items,
        'total_qty': total_qty,
        'valuation': valuation,
        'categories': categories,
        'stocks': stocks,
    })
