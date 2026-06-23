import json
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db import transaction
from django.utils import timezone
from django.template.loader import render_to_string
from .models import Sale, SaleItem, Payment, Invoice
from .forms import SaleForm, SaleItemFormSet
from apps.inventory.models import StockBatch, StockAlert
from apps.products.models import Product
from apps.customers.models import CreditCustomer
from apps.branches.models import Branch

@login_required
def pos(request):
    """Mobile-friendly POS interface"""
    branch = request.user.branch if not request.user.is_owner else None
    customers = CreditCustomer.objects.filter(is_active=True)
    return render(request, 'sales/pos.html', {
        'customers': customers,
        'branch': branch,
    })

@login_required
def pos_load_product(request):
    """AJAX: Load product by barcode or search"""
    barcode = request.GET.get('barcode', '')
    product_id = request.GET.get('product_id', '')
    branch_id = request.GET.get('branch_id', request.user.branch_id)
    
    if not request.user.is_owner and not branch_id:
        branch_id = request.user.branch_id
    
    try:
        if barcode:
            product = Product.objects.get(barcode=barcode, is_active=True)
        elif product_id:
            product = Product.objects.get(id=product_id, is_active=True)
        else:
            return JsonResponse({'success': False, 'error': 'No identifier provided'})
        
        # Check stock availability
        batches = StockBatch.objects.filter(
            product=product,
            branch_id=branch_id,
            is_active=True,
            quantity__gt=0,
            expiry_date__gte=timezone.now().date()
        ).order_by('expiry_date')
        
        if not batches.exists():
            return JsonResponse({'success': False, 'error': f'{product.name} is out of stock!'})
        
        total_stock = sum(b.quantity for b in batches)
        
        return JsonResponse({
'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'barcode': product.barcode,
                'price': float(product.selling_price),
                'stock': total_stock,
                'is_prescription': product.is_prescription_only,
                'image': product.image.url if product.image else '',
                'selling_unit': product.get_selling_unit_display(),
                'purchase_unit': product.get_purchase_unit_display(),
                'per_unit': float(product.units_per_purchase_unit),
                'is_multi_unit': product.is_multi_unit,
            }
        })
    except Product.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Product not found'})

@login_required
@transaction.atomic
def pos_complete_sale(request):
    """Complete a sale transaction"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    
    try:
        data = json.loads(request.body)
        items_data = data.get('items', [])
        payments_data = data.get('payments', [])
        discount = Decimal(str(data.get('discount', 0)))
        customer_id = data.get('customer_id')
        branch_id = data.get('branch_id', request.user.branch_id)
        
        if not items_data:
            return JsonResponse({'success': False, 'error': 'No items in cart'})
        
        if not payments_data:
            return JsonResponse({'success': False, 'error': 'No payment method selected'})
        
        customer = None
        if customer_id:
            customer = get_object_or_404(CreditCustomer, pk=customer_id)
        
        # Calculate totals
        subtotal = Decimal('0')
        sale_items = []
        
        for item in items_data:
            product = get_object_or_404(Product, pk=item['product_id'])
            quantity = int(item['quantity'])
            price = Decimal(str(item['price']))
            item_subtotal = price * quantity
            
            # Get oldest batch first (FIFO)
            batches = StockBatch.objects.filter(
                product=product,
                branch_id=branch_id,
                is_active=True,
                quantity__gt=0,
                expiry_date__gte=timezone.now().date()
            ).order_by('expiry_date')
            
            if not batches.exists():
                return JsonResponse({'success': False, 'error': f'{product.name} is out of stock!'})
            
            to_deduct = quantity
            batch_used = None
            for batch in batches:
                if to_deduct <= 0:
                    break
                if batch.quantity >= to_deduct:
                    batch.quantity -= to_deduct
                    batch_used = batch
                    to_deduct = 0
                else:
                    to_deduct -= batch.quantity
                    batch.quantity = 0
                    batch.is_active = False
                batch.save()
            
            if to_deduct > 0:
                return JsonResponse({'success': False, 'error': f'Not enough stock for {product.name}'})
            
            sale_items.append({
                'product': product,
                'batch': batch_used,
                'quantity': quantity,
                'price': price,
                'subtotal': item_subtotal,
            })
            subtotal += item_subtotal
        
        total = subtotal - discount
        
        # Create sale
        sale = Sale.objects.create(
            branch_id=branch_id,
            customer=customer,
            cashier=request.user,
            subtotal=subtotal,
            discount=discount,
            total=total,
            is_credit_sale=bool(customer),
        )
        
        # Create sale items
        for item in sale_items:
            SaleItem.objects.create(
                sale=sale,
                product=item['product'],
                batch=item['batch'],
                quantity=item['quantity'],
                price=item['price'],
                subtotal=item['subtotal'],
            )
        
        # Create payments
        for pmt in payments_data:
            Payment.objects.create(
                sale=sale,
                method=pmt['method'],
                amount=Decimal(str(pmt['amount'])),
                reference=pmt.get('reference', ''),
            )
        
        # If credit customer, update balance
        if customer:
            customer.current_balance += total
            customer.save()
        
        # Check low stock alerts
        for item in sale_items:
            total_qty = sum(
                b.quantity for b in StockBatch.objects.filter(
                    product=item['product'], branch_id=branch_id, is_active=True
                )
            )
            if total_qty <= item['product'].alert_quantity:
                StockAlert.objects.create(
                    product=item['product'],
                    branch_id=branch_id,
                    current_quantity=total_qty,
                    alert_quantity=item['product'].alert_quantity,
                )
        
        return JsonResponse({
            'success': True,
            'receipt_number': sale.receipt_number,
            'sale_id': sale.id,
            'total': float(total),
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def sale_list(request):
    branch = request.user.branch if not request.user.is_owner else None
    sales = Sale.objects.all()
    if branch:
        sales = sales.filter(branch=branch)
    sales = sales.select_related('branch', 'cashier', 'customer').order_by('-sale_date')
    return render(request, 'sales/sale_list.html', {'sales': sales})

@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'sales/sale_detail.html', {'sale': sale})

@login_required
def sale_receipt(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'sales/receipt.html', {'sale': sale})

@login_required
def invoice_list(request):
    branch = request.user.branch if not request.user.is_owner else None
    invoices = Invoice.objects.all()
    if branch:
        invoices = invoices.filter(branch=branch)
    invoices = invoices.select_related('customer', 'branch').order_by('-issue_date')
    return render(request, 'sales/invoice_list.html', {'invoices': invoices})

@login_required
def invoice_create(request):
    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        subtotal = Decimal(request.POST.get('subtotal', 0))
        discount = Decimal(request.POST.get('discount', 0))
        total = subtotal - discount
        due_days = int(request.POST.get('due_days', 30))
        is_proforma = request.POST.get('is_proforma') == 'on'
        
        customer = get_object_or_404(CreditCustomer, pk=customer_id)
        branch_id = request.POST.get('branch_id', request.user.branch_id)
        
        invoice = Invoice.objects.create(
            customer=customer,
            branch_id=branch_id,
            due_date=timezone.now().date() + timezone.timedelta(days=due_days),
            subtotal=subtotal,
            discount=discount,
            total=total,
            is_proforma=is_proforma,
            notes=request.POST.get('notes', ''),
        )
        messages.success(request, f'Invoice {invoice.invoice_number} created!')
        return redirect('sales:invoice_detail', pk=invoice.pk)
    
    customers = CreditCustomer.objects.filter(is_active=True)
    return render(request, 'sales/invoice_form.html', {'customers': customers})

@login_required
def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    return render(request, 'sales/invoice_detail.html', {'invoice': invoice})

@login_required
def invoice_print(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    return render(request, 'sales/invoice_print.html', {'invoice': invoice})

@login_required
def proforma_print(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    return render(request, 'sales/proforma_print.html', {'invoice': invoice})


@login_required
@transaction.atomic
def sale_edit(request, pk):
    """Edit an existing sale - inline formset for items + stock restoration."""
    sale = get_object_or_404(Sale, pk=pk)
    
    # Only allow editing sales from today (or within allowed window)
    if request.method == 'POST':
        form = SaleForm(request.POST, instance=sale)
        formset = SaleItemFormSet(request.POST, instance=sale)
        
        if form.is_valid() and formset.is_valid():
            try:
                # --- Step 1: Restore original stock ---
                original_items = SaleItem.objects.filter(sale=sale)
                for item in original_items:
                    batch = item.batch
                    batch.quantity += item.quantity
                    batch.is_active = True
                    batch.save()
                
                # --- Step 2: Save the sale header ---
                sale = form.save(commit=False)
                
                # --- Step 3: Process formset (deletes old items, creates new) ---
                old_items = list(sale.items.all())
                formset.save()
                
                # --- Step 4: Deduct stock for new/updated items ---
                new_items = sale.items.all()
                for item in new_items:
                    product = item.product
                    quantity = item.quantity
                    
                    # Check if this item already had stock deducted (was restored above)
                    # Find a suitable batch for this product
                    batches = StockBatch.objects.filter(
                        product=product,
                        branch=sale.branch,
                        is_active=True,
                        quantity__gt=0,
                        expiry_date__gte=timezone.now().date()
                    ).order_by('expiry_date')
                    
                    if not batches.exists():
                        raise ValueError(f'{product.name} is out of stock for re-deduction!')
                    
                    to_deduct = quantity
                    for batch in batches:
                        if to_deduct <= 0:
                            break
                        if batch.quantity >= to_deduct:
                            batch.quantity -= to_deduct
                            item.batch = batch
                            to_deduct = 0
                        else:
                            to_deduct -= batch.quantity
                            batch.quantity = 0
                            batch.is_active = False
                        batch.save()
                    
                    if to_deduct > 0:
                        raise ValueError(f'Not enough stock to fulfill {product.name}')
                    
                    # Update the item's batch reference
                    item.save()
                
                # --- Step 5: Recalculate totals ---
                new_subtotal = sum(item.subtotal for item in new_items)
                sale.subtotal = new_subtotal
                sale.total = max(0, new_subtotal - sale.discount)
                sale.save()
                
                messages.success(request, f'Sale {sale.receipt_number} updated successfully!')
                return redirect('sales:sale_detail', pk=sale.pk)
                
            except Exception as e:
                # Restore stock one more time to undo partial changes
                # (transaction.atomic will rollback everything on exception)
                messages.error(request, f'Error updating sale: {str(e)}')
                return redirect('sales:sale_edit', pk=sale.pk)
    else:
        form = SaleForm(instance=sale)
        formset = SaleItemFormSet(instance=sale)
    
    branches = Branch.objects.filter(is_active=True)
    return render(request, 'sales/sale_form.html', {
        'form': form,
        'formset': formset,
        'sale': sale,
        'branches': branches,
    })


@login_required
@transaction.atomic
def sale_delete(request, pk):
    """Delete a sale and restore all stock to original batches."""
    sale = get_object_or_404(Sale, pk=pk)
    
    if request.method == 'POST':
        try:
            receipt_number = sale.receipt_number
            
            # Restore all stock to original batches
            for item in SaleItem.objects.filter(sale=sale):
                batch = item.batch
                batch.quantity += item.quantity
                batch.is_active = True
                batch.save()
            
            # If credit sale, reduce customer balance
            if sale.customer and sale.is_credit_sale:
                sale.customer.current_balance = max(
                    0, sale.customer.current_balance - sale.total
                )
                sale.customer.save()
            
            # Delete sale (cascades to SaleItem, Payment)
            sale.delete()
            
            messages.success(request, f'Sale {receipt_number} deleted. Stock restored.')
            return redirect('sales:sale_list')
            
        except Exception as e:
            messages.error(request, f'Error deleting sale: {str(e)}')
    
    return render(request, 'sales/sale_confirm_delete.html', {'sale': sale})


# ===== QUICK SALE (Manual Entry) =====

@login_required
def quick_sale(request):
    """Manual sale entry form for non-POS environments."""
    branch = request.user.branch if not request.user.is_owner else None
    customers = CreditCustomer.objects.filter(is_active=True)
    products_json = []
    for p in Product.objects.filter(is_active=True).only(
        'id', 'name', 'barcode', 'selling_price', 'selling_unit', 'purchase_unit', 'units_per_purchase_unit'
    ):
        products_json.append({
            'id': p.id,
            'name': p.name,
            'barcode': p.barcode,
            'price': float(p.selling_price),
            'selling_unit': p.get_selling_unit_display(),
            'purchase_unit': p.get_purchase_unit_display(),
            'per_unit': float(p.units_per_purchase_unit),
            'is_multi_unit': p.is_multi_unit,
            'purchase_unit_label': p.purchase_unit_label,
        })
    return render(request, 'sales/quick_sale.html', {
        'customers': customers,
        'branch': branch,
        'products_json': json.dumps(products_json),
    })


@login_required
def quick_sale_load_product(request):
    """AJAX: Load product details for quick sale."""
    product_id = request.GET.get('product_id', '')
    branch_id = request.GET.get('branch_id', request.user.branch_id)

    if not request.user.is_owner and not branch_id:
        branch_id = request.user.branch_id

    try:
        product = Product.objects.get(id=product_id, is_active=True)
        batches = StockBatch.objects.filter(
            product=product,
            branch_id=branch_id,
            is_active=True,
            quantity__gt=0,
            expiry_date__gte=timezone.now().date()
        ).order_by('expiry_date')

        total_stock = sum(b.quantity for b in batches)

        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'barcode': product.barcode,
                'price': float(product.selling_price),
                'stock': total_stock,
                'selling_unit': product.get_selling_unit_display(),
                'purchase_unit': product.get_purchase_unit_display(),
                'per_unit': float(product.units_per_purchase_unit),
                'is_multi_unit': product.is_multi_unit,
                'purchase_unit_label': product.purchase_unit_label,
                'is_prescription': product.is_prescription_only,
            }
        })
    except Product.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Product not found'})


@login_required
@transaction.atomic
def quick_sale_complete(request):
    """Complete a quick sale (manual entry)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        data = json.loads(request.body)
        items_data = data.get('items', [])
        payments_data = data.get('payments', [])
        discount = Decimal(str(data.get('discount', 0)))
        customer_id = data.get('customer_id')
        branch_id = data.get('branch_id', request.user.branch_id)

        if not items_data:
            return JsonResponse({'success': False, 'error': 'No items in cart'})

        if not payments_data:
            return JsonResponse({'success': False, 'error': 'No payment method selected'})

        customer = None
        if customer_id:
            customer = get_object_or_404(CreditCustomer, pk=customer_id)

        subtotal = Decimal('0')
        sale_items = []

        for item in items_data:
            product = get_object_or_404(Product, pk=item['product_id'])
            quantity = int(item['quantity'])
            price = Decimal(str(item['price']))
            item_subtotal = price * quantity

            batches = StockBatch.objects.filter(
                product=product,
                branch_id=branch_id,
                is_active=True,
                quantity__gt=0,
                expiry_date__gte=timezone.now().date()
            ).order_by('expiry_date')

            if not batches.exists():
                return JsonResponse({'success': False, 'error': f'{product.name} is out of stock!'})

            to_deduct = quantity
            batch_used = None
            for batch in batches:
                if to_deduct <= 0:
                    break
                if batch.quantity >= to_deduct:
                    batch.quantity -= to_deduct
                    batch_used = batch
                    to_deduct = 0
                else:
                    to_deduct -= batch.quantity
                    batch.quantity = 0
                    batch.is_active = False
                batch.save()

            if to_deduct > 0:
                return JsonResponse({'success': False, 'error': f'Not enough stock for {product.name}'})

            sale_items.append({
                'product': product,
                'batch': batch_used,
                'quantity': quantity,
                'price': price,
                'subtotal': item_subtotal,
            })
            subtotal += item_subtotal

        total = subtotal - discount

        sale = Sale.objects.create(
            branch_id=branch_id,
            customer=customer,
            cashier=request.user,
            subtotal=subtotal,
            discount=discount,
            total=total,
            is_credit_sale=bool(customer),
        )

        for item in sale_items:
            SaleItem.objects.create(
                sale=sale,
                product=item['product'],
                batch=item['batch'],
                quantity=item['quantity'],
                price=item['price'],
                subtotal=item['subtotal'],
            )

        for pmt in payments_data:
            Payment.objects.create(
                sale=sale,
                method=pmt['method'],
                amount=Decimal(str(pmt['amount'])),
                reference=pmt.get('reference', ''),
            )

        if customer:
            customer.current_balance += total
            customer.save()

        for item in sale_items:
            total_qty = sum(
                b.quantity for b in StockBatch.objects.filter(
                    product=item['product'], branch_id=branch_id, is_active=True
                )
            )
            if total_qty <= item['product'].alert_quantity:
                StockAlert.objects.create(
                    product=item['product'],
                    branch_id=branch_id,
                    current_quantity=total_qty,
                    alert_quantity=item['product'].alert_quantity,
                )

        return JsonResponse({
            'success': True,
            'receipt_number': sale.receipt_number,
            'sale_id': sale.id,
            'total': float(total),
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
