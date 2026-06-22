from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from .models import CreditCustomer
from .forms import CreditCustomerForm, CustomerPaymentForm
from apps.sales.models import Invoice

@login_required
def customer_list(request):
    customers = CreditCustomer.objects.filter(is_active=True)
    return render(request, 'customers/customer_list.html', {'customers': customers})

@login_required
def customer_create(request):
    if request.method == 'POST':
        form = CreditCustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer added!')
            return redirect('customers:customer_list')
    else:
        form = CreditCustomerForm()
    return render(request, 'customers/customer_form.html', {'form': form, 'title': 'Add Credit Customer'})

@login_required
def customer_edit(request, pk):
    customer = get_object_or_404(CreditCustomer, pk=pk)
    if request.method == 'POST':
        form = CreditCustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated!')
            return redirect('customers:customer_list')
    else:
        form = CreditCustomerForm(instance=customer)
    return render(request, 'customers/customer_form.html', {'form': form, 'title': 'Edit Customer'})

@login_required
def customer_payments(request, pk):
    customer = get_object_or_404(CreditCustomer, pk=pk)
    invoices = Invoice.objects.filter(customer=customer).exclude(status='paid').order_by('-issue_date')
    
    if request.method == 'POST':
        form = CustomerPaymentForm(request.POST, customer=customer)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            invoice = form.cleaned_data['invoice']
            customer.current_balance -= amount
            customer.save()
            invoice.paid_amount += amount
            if invoice.paid_amount >= invoice.total:
                invoice.status = 'paid'
            elif invoice.paid_amount > 0:
                invoice.status = 'partial'
            invoice.save()
            messages.success(request, f'Payment of TSH {amount:,.0f} received!')
            return redirect('customers:customer_payments', pk=customer.pk)
    else:
        form = CustomerPaymentForm(customer=customer)
    
    return render(request, 'customers/customer_payments.html', {
        'customer': customer, 'invoices': invoices, 'form': form
    })

@login_required
def customer_invoices(request, pk):
    customer = get_object_or_404(CreditCustomer, pk=pk)
    invoices = Invoice.objects.filter(customer=customer).order_by('-issue_date')
    return render(request, 'customers/customer_invoices.html', {
        'customer': customer, 'invoices': invoices
    })
