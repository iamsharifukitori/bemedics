from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q, F
from django.utils import timezone
from .models import StockBatch, StockAlert
from .forms import StockBatchForm
from apps.products.models import Product


@login_required
def stock_list(request):
    branch = request.user.branch if not request.user.is_owner else None
    stocks = StockBatch.objects.filter(is_active=True)
    if branch:
        stocks = stocks.filter(branch=branch)
    stocks = stocks.select_related('product', 'branch').order_by('expiry_date')
    
    query = request.GET.get('q', '')
    if query:
        stocks = stocks.filter(Q(product__name__icontains=query) | Q(batch_number__icontains=query))
    
    total_stock = stocks.aggregate(total=Sum('quantity'))['total'] or 0
    expired = stocks.filter(expiry_date__lt=timezone.now().date()).count()
    expiring_soon = stocks.filter(
        expiry_date__gte=timezone.now().date(),
        expiry_date__lte=timezone.now().date() + timezone.timedelta(days=30)
    ).count()
    
    return render(request, 'inventory/stock_list.html', {
        'stocks': stocks, 'total_stock': total_stock,
        'expired': expired, 'expiring_soon': expiring_soon
    })


@login_required
def batch_add(request):
    if request.method == 'POST':
        form = StockBatchForm(request.POST)
        if form.is_valid():
            batch = form.save(commit=False)
            if not request.user.is_owner:
                batch.branch = request.user.branch
            batch.save()
            if batch.quantity <= batch.product.alert_quantity:
                StockAlert.objects.create(
                    product=batch.product,
                    branch=batch.branch,
                    current_quantity=batch.quantity,
                    alert_quantity=batch.product.alert_quantity
                )
            messages.success(request, 'Stock batch added successfully!')
            return redirect('inventory:stock_list')
    else:
        form = StockBatchForm()
        if not request.user.is_owner:
            form.fields['branch'].queryset = form.fields['branch'].queryset.filter(id=request.user.branch_id)
            form.initial['branch'] = request.user.branch
    return render(request, 'inventory/batch_form.html', {'form': form, 'title': 'Add Stock Batch'})


@login_required
def batch_edit(request, pk):
    batch = get_object_or_404(StockBatch, pk=pk)
    if request.method == 'POST':
        form = StockBatchForm(request.POST, instance=batch)
        if form.is_valid():
            form.save()
            messages.success(request, 'Batch updated!')
            return redirect('inventory:stock_list')
    else:
        form = StockBatchForm(instance=batch)
    return render(request, 'inventory/batch_form.html', {'form': form, 'title': 'Edit Stock Batch'})


@login_required
def stock_alerts(request):
    branch = request.user.branch if not request.user.is_owner else None
    alerts = StockAlert.objects.filter(is_resolved=False)
    if branch:
        alerts = alerts.filter(branch=branch)
    alerts = alerts.select_related('product', 'branch').order_by('-created_at')
    return render(request, 'inventory/stock_alerts.html', {'alerts': alerts})


@login_required
def resolve_alert(request, pk):
    alert = get_object_or_404(StockAlert, pk=pk)
    alert.is_resolved = True
    alert.resolved_at = timezone.now()
    alert.save()
    messages.success(request, 'Alert resolved!')
    return redirect('inventory:stock_alerts')


@login_required
def stock_transfer(request):
    from apps.branches.models import Branch
    
    branches = Branch.objects.filter(is_active=True)
    
    if request.method == 'POST':
        product_id = request.POST.get('product')
        from_branch_id = request.POST.get('from_branch')
        to_branch_id = request.POST.get('to_branch')
        quantity = int(request.POST.get('quantity', 0))
        
        if quantity <= 0:
            messages.error(request, 'Quantity must be greater than 0.')
            return redirect('inventory:stock_transfer')
        
        product = get_object_or_404(Product, pk=product_id)
        
        batches = StockBatch.objects.filter(
            product=product,
            branch_id=from_branch_id,
            is_active=True,
            quantity__gt=0,
            expiry_date__gte=timezone.now().date()
        ).order_by('expiry_date')
        
        if not batches.exists():
            messages.error(request, f'No stock available for {product.name} in source branch.')
            return redirect('inventory:stock_transfer')
        
        total_available = sum(b.quantity for b in batches)
        if total_available < quantity:
            messages.error(request, f'Only {total_available} units available for transfer.')
            return redirect('inventory:stock_transfer')
        
        to_deduct = quantity
        transferred_batch = None
        for batch in batches:
            if to_deduct <= 0:
                break
            if batch.quantity >= to_deduct:
                batch.quantity -= to_deduct
                transferred_batch = batch
                to_deduct = 0
            else:
                to_deduct -= batch.quantity
                batch.quantity = 0
                batch.is_active = False
            batch.save()
        
        if transferred_batch:
            StockBatch.objects.create(
                product=product,
                branch_id=to_branch_id,
                batch_number=transferred_batch.batch_number,
                expiry_date=transferred_batch.expiry_date,
                quantity=quantity,
                purchase_price=transferred_batch.purchase_price,
                selling_price=transferred_batch.selling_price or product.selling_price,
            )
        
        messages.success(request, f'Transferred {quantity} units of {product.name} successfully!')
        return redirect('inventory:stock_list')
    
    products = Product.objects.filter(is_active=True)
    return render(request, 'inventory/stock_transfer.html', {
        'branches': branches,
        'products': products,
    })
