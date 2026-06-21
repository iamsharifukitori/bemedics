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
from apps.inventory.models import StockBatch, StockAlert
from apps.products.models import Product
from apps.customers.models import CreditCustomer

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
