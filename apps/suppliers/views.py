from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from .models import Supplier
from .forms import SupplierForm, SupplierPaymentForm
from apps.purchases.models import PurchaseOrder

@login_required
def supplier_list(request):
    suppliers = Supplier.objects.filter(is_active=True)
    return render(request, 'suppliers/supplier_list.html', {'suppliers': suppliers})

@login_required
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier added!')
            return redirect('suppliers:supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'suppliers/supplier_form.html', {'form': form, 'title': 'Add Supplier'})

@login_required
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier updated!')
            return redirect('suppliers:supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'suppliers/supplier_form.html', {'form': form, 'title': 'Edit Supplier'})

@login_required
def supplier_payments(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    purchase_orders = PurchaseOrder.objects.filter(
        supplier=supplier
    ).filter(balance__gt=0).order_by('-created_at')
    
    if request.method == 'POST':
        form = SupplierPaymentForm(request.POST, supplier=supplier)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            po = form.cleaned_data['purchase_order']
            supplier.current_balance -= amount
            supplier.save()
            po.paid_amount += amount
            po.save()
            messages.success(request, f'Payment of TSH {amount:,.0f} recorded!')
            return redirect('suppliers:supplier_payments', pk=supplier.pk)
    else:
        form = SupplierPaymentForm(supplier=supplier)
    
    return render(request, 'suppliers/supplier_payments.html', {
        'supplier': supplier,
        'purchase_orders': purchase_orders,
        'form': form
    })


@login_required
def supplier_toggle_active(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    supplier.is_active = not supplier.is_active
    supplier.save()
    status = 'activated' if supplier.is_active else 'deactivated'
    messages.info(request, f'Supplier {supplier.name} {status}')
    return redirect('suppliers:supplier_list')
