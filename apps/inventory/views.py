import json
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q, F
from django.http import JsonResponse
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


@login_required
def batch_add_by_barcode(request):
    """Add stock by scanning a barcode."""
    if request.method == 'POST':
        # Form submission
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 0))
        batch_number = request.POST.get('batch_number', '')
        expiry_date = request.POST.get('expiry_date', '')
        purchase_price = request.POST.get('purchase_price', 0)
        branch_id = request.POST.get('branch')

        if quantity <= 0:
            messages.error(request, 'Quantity must be greater than 0.')
            return redirect('inventory:batch_add_by_barcode')

        if not batch_number:
            messages.error(request, 'Batch number is required.')
            return redirect('inventory:batch_add_by_barcode')

        if not expiry_date:
            messages.error(request, 'Expiry date is required.')
            return redirect('inventory:batch_add_by_barcode')

        product = get_object_or_404(Product, pk=product_id)
        
        # Use user's branch if not owner
        if not branch_id or not request.user.is_owner:
            branch_id = request.user.branch_id

        # Check if batch already exists for this product/branch
        existing_batch = StockBatch.objects.filter(
            product=product,
            branch_id=branch_id,
            batch_number=batch_number
        ).first()

        if existing_batch:
            # Add to existing batch
            existing_batch.quantity += quantity
            if purchase_price:
                existing_batch.purchase_price = Decimal(str(purchase_price))
            existing_batch.save()
            batch = existing_batch
        else:
            # Create new batch
            batch = StockBatch.objects.create(
                product=product,
                branch_id=branch_id,
                batch_number=batch_number,
                expiry_date=expiry_date,
                quantity=quantity,
                purchase_price=Decimal(str(purchase_price)) if purchase_price else product.cost_price,
            )

        # Check low stock alert
        total_qty = StockBatch.objects.filter(
            product=product, branch_id=branch_id, is_active=True
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        if total_qty <= product.alert_quantity:
            StockAlert.objects.create(
                product=product,
                branch_id=branch_id,
                current_quantity=total_qty,
                alert_quantity=product.alert_quantity,
            )

        messages.success(request, f'Added {quantity} units of {product.name} to stock!')
        return redirect('inventory:stock_list')

        # GET request - show the barcode scanner page
    from apps.branches.models import Branch
    branches = Branch.objects.filter(is_active=True)
    return render(request, 'inventory/stock_add_barcode.html', {
        'branches': branches,
    })


@login_required
def stock_lookup_by_barcode(request):
    """AJAX: Lookup product by barcode for stock addition."""
    barcode = request.GET.get('barcode', '')
    if not barcode:
        return JsonResponse({'success': False, 'error': 'No barcode provided'})

    try:
        product = Product.objects.get(barcode=barcode, is_active=True)
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'barcode': product.barcode,
                'sku': product.sku,
                'brand': product.brand.name,
                'category': product.subcategory.category.name,
                'subcategory': product.subcategory.name,
                'manufacturer': product.manufacturer.name,
                'selling_price': float(product.selling_price),
                'cost_price': float(product.cost_price),
                'has_expiry': product.has_expiry,
                'is_prescription_only': product.is_prescription_only,
                'image': product.image.url if product.image else '',
            }
                })
    except Product.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Product not found with this barcode'})


@login_required
def receive_stock(request):
    """
    Multi-item stock receiving page.
    GET: Render page with pre-loaded product data for client-side search.
    POST: Accept JSON array of items to add to stock.
    """
    if request.method == 'POST':
        try:
            items = json.loads(request.POST.get('items_json', '[]'))
        except json.JSONDecodeError:
            messages.error(request, 'Invalid data received.')
            return redirect('inventory:receive_stock')

        if not items:
            messages.error(request, 'No items to receive.')
            return redirect('inventory:receive_stock')

        branch_id = request.user.branch_id if not request.user.is_owner else None
        added_count = 0
        error_count = 0

        for item in items:
            product_id = item.get('product_id')
            quantity = int(item.get('quantity', 0))
            batch_number = item.get('batch_number', '').strip()
            expiry_date = item.get('expiry_date', '')
            purchase_price = item.get('purchase_price', 0)

            if quantity <= 0 or not batch_number or not expiry_date:
                error_count += 1
                continue

            try:
                product = Product.objects.get(pk=product_id, is_active=True)
            except Product.DoesNotExist:
                error_count += 1
                continue

            this_branch_id = branch_id
            if request.user.is_owner and item.get('branch_id'):
                this_branch_id = item['branch_id']

            if not this_branch_id:
                error_count += 1
                continue

            existing_batch = StockBatch.objects.filter(
                product=product,
                branch_id=this_branch_id,
                batch_number=batch_number
            ).first()

            if existing_batch:
                existing_batch.quantity += quantity
                if purchase_price:
                    existing_batch.purchase_price = Decimal(str(purchase_price))
                existing_batch.save()
            else:
                StockBatch.objects.create(
                    product=product,
                    branch_id=this_branch_id,
                    batch_number=batch_number,
                    expiry_date=expiry_date,
                    quantity=quantity,
                    purchase_price=Decimal(str(purchase_price)) if purchase_price else product.cost_price,
                )

            total_qty = StockBatch.objects.filter(
                product=product, branch_id=this_branch_id, is_active=True
            ).aggregate(total=Sum('quantity'))['total'] or 0

            if total_qty <= product.alert_quantity:
                StockAlert.objects.create(
                    product=product,
                    branch_id=this_branch_id,
                    current_quantity=total_qty,
                    alert_quantity=product.alert_quantity,
                )

            added_count += 1

        if added_count > 0:
            messages.success(request, f'Successfully received {added_count} item(s) into stock!')
        if error_count > 0:
            messages.warning(request, f'{error_count} item(s) had errors and were skipped.')

        return redirect('inventory:stock_list')

        # GET: Render with all active products for client-side search
    products = Product.objects.filter(is_active=True).select_related('manufacturer')
    product_data = []
    for p in products:
        product_data.append({
            'id': p.id,
            'name': p.name,
            'barcode': p.barcode,
            'price': float(p.selling_price),
            'cost_price': float(p.cost_price or 0),
            'generic': p.manufacturer.name if p.manufacturer else '',
            'selling_unit': p.get_selling_unit_display(),
            'purchase_unit': p.get_purchase_unit_display(),
            'per_unit': float(p.units_per_purchase_unit),
            'is_multi_unit': p.is_multi_unit,
        })

    context = {
        'product_data': json.dumps(product_data),
    }

    if request.user.is_owner:
        from apps.branches.models import Branch
        context['branches'] = Branch.objects.filter(is_active=True)

    return render(request, 'inventory/receive_stock.html', context)
