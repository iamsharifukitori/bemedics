from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import PurchaseOrder, PurchaseOrderItem
from apps.inventory.models import StockBatch, StockAlert
from .forms import PurchaseOrderForm, PurchaseOrderItemForm, ReceiveGoodsForm

@login_required
def purchase_order_list(request):
    branch = request.user.branch if not request.user.is_owner else None
    orders = PurchaseOrder.objects.all()
    if branch:
        orders = orders.filter(branch=branch)
    orders = orders.select_related('supplier', 'branch').order_by('-created_at')
    return render(request, 'purchases/purchase_order_list.html', {'orders': orders})

@login_required
def purchase_order_create(request):
    if request.method == 'POST':
        form = PurchaseOrderForm(request.POST)
        item_form = PurchaseOrderItemForm(request.POST)
        if form.is_valid() and item_form.is_valid():
            po = form.save(commit=False)
            po.created_by = request.user
            if not request.user.is_owner:
                po.branch = request.user.branch
            po.save()
            # Save items
            products = request.POST.getlist('product')
            quantities = request.POST.getlist('quantity')
            costs = request.POST.getlist('unit_cost')
            for i in range(len(products)):
                if products[i] and quantities[i] and costs[i]:
                    from apps.products.models import Product
                    product = Product.objects.get(id=products[i])
                    qty = int(quantities[i])
                    cost = float(costs[i])
                    PurchaseOrderItem.objects.create(
                        purchase_order=po,
                        product=product,
                        quantity_ordered=qty,
                        unit_cost=cost,
                        subtotal=qty * cost
                    )
            # Calculate totals
            items = po.items.all()
            po.subtotal = sum(item.subtotal for item in items)
            po.grand_total = po.subtotal + po.tax
            po.save()
            
            messages.success(request, f'Purchase Order PO-{po.po_number} created!')
            return redirect('purchases:purchase_order_detail', pk=po.pk)
    else:
        form = PurchaseOrderForm()
        item_form = PurchaseOrderItemForm()
        if not request.user.is_owner:
            form.fields['branch'].queryset = form.fields['branch'].queryset.filter(id=request.user.branch_id)
            form.initial['branch'] = request.user.branch
    
    return render(request, 'purchases/purchase_order_form.html', {
        'form': form, 'item_form': item_form, 'title': 'Create Purchase Order'
    })

@login_required
def purchase_order_detail(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    return render(request, 'purchases/purchase_order_detail.html', {'order': po})

@login_required
def purchase_order_receive(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    if request.method == 'POST':
        for item in po.items.all():
            qty_received = int(request.POST.get(f'qty_{item.id}', 0))
            expiry_date = request.POST.get(f'expiry_{item.id}', '')
            batch_no = request.POST.get(f'batch_{item.id}', '')
            
            if qty_received > 0 and expiry_date and batch_no:
                item.quantity_received += qty_received
                item.save()
                
                                # Convert purchase units (e.g. boxes) to selling units (e.g. tablets)
                product = item.product
                upu = product.units_per_purchase_unit
                quantity_in_selling_units = int(qty_received * upu)
                cost_per_selling_unit = item.unit_cost / upu if upu > 1 else item.unit_cost

                StockBatch.objects.create(
                    product=product,
                    branch=po.branch,
                    batch_number=batch_no,
                    expiry_date=expiry_date,
                    quantity=quantity_in_selling_units,
                    purchase_price=cost_per_selling_unit
                )

                # Update product cost price as weighted average (optional)
                total_stock_qty = sum(
                    sb.quantity for sb in StockBatch.objects.filter(
                        product=product, branch=po.branch, is_active=True
                    )
                )
                if total_stock_qty > 0:
                    total_stock_cost = sum(
                        sb.quantity * sb.purchase_price for sb in StockBatch.objects.filter(
                            product=product, branch=po.branch, is_active=True
                        )
                    )
                    product.cost_price = total_stock_cost / total_stock_qty
                    product.save(update_fields=['cost_price'])
                
                # Check stock alert
                total_qty = sum(
                    sb.quantity for sb in StockBatch.objects.filter(
                        product=item.product, branch=po.branch, is_active=True
                    )
                )
                if total_qty <= item.product.alert_quantity:
                    StockAlert.objects.get_or_create(
                        product=item.product,
                        branch=po.branch,
                        defaults={
                            'current_quantity': total_qty,
                            'alert_quantity': item.product.alert_quantity
                        }
                    )
        
        # Update PO status
        all_received = all(
            item.quantity_received >= item.quantity_ordered for item in po.items.all()
        )
        any_received = any(
            item.quantity_received > 0 for item in po.items.all()
        )
        if all_received:
            po.status = 'received'
        elif any_received:
            po.status = 'partial'
        po.save()
        
        # Update supplier balance
        po.supplier.current_balance += po.grand_total - po.paid_amount
        po.supplier.save()
        
        messages.success(request, 'Goods received successfully!')
        return redirect('purchases:purchase_order_detail', pk=po.pk)
    
    return render(request, 'purchases/purchase_order_receive.html', {'order': po})

@login_required
def purchase_order_print(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    return render(request, 'purchases/purchase_order_print.html', {'order': po})
