import csv
import io
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from .models import Product, Category, Subcategory, Brand, Manufacturer
from .forms import ProductForm, CategoryForm, BrandForm, ManufacturerForm
from apps.suppliers.models import Supplier


@login_required
def product_list(request):
    products = Product.objects.filter(is_active=True).select_related('brand', 'subcategory', 'manufacturer')
    query = request.GET.get('q', '')
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(barcode__icontains=query) | Q(sku__icontains=query)
        )
    return render(request, 'products/product_list.html', {'products': products, 'query': query})


@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product created successfully!')
            return redirect('products:product_list')
    else:
        form = ProductForm()
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Create Product'})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('products:product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Edit Product'})


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.is_active = False
    product.save()
    messages.info(request, 'Product deactivated.')
    return redirect('products:product_list')


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'products/product_detail.html', {'product': product})


@login_required
def product_by_barcode(request, barcode):
    try:
        product = Product.objects.get(barcode=barcode, is_active=True)
        return JsonResponse({'success': True, 'product': {
            'id': product.id,
            'name': product.name,
            'barcode': product.barcode,
            'sku': product.sku,
            'selling_price': float(product.selling_price),
            'cost_price': float(product.cost_price),
            'is_prescription_only': product.is_prescription_only,
        }})
    except Product.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Product not found'})


@login_required
def product_search(request):
    q = request.GET.get('q', '')
    products = Product.objects.filter(
        Q(name__icontains=q) | Q(barcode__icontains=q),
        is_active=True
    )[:20]
    data = [{
        'id': p.id, 'name': p.name, 'barcode': p.barcode, 'price': float(p.selling_price),
        'selling_unit': p.get_selling_unit_display(),
        'purchase_unit': p.get_purchase_unit_display(),
        'per_unit': float(p.units_per_purchase_unit),
        'is_multi_unit': p.is_multi_unit,
    } for p in products]
    return JsonResponse({'products': data})


@login_required
def product_unit_info(request, pk):
    """AJAX: Get unit conversion info for a product."""
    try:
        product = Product.objects.get(pk=pk)
        return JsonResponse({
            'success': True,
            'selling_unit': product.get_selling_unit_display(),
            'purchase_unit': product.get_purchase_unit_display(),
            'per_unit': float(product.units_per_purchase_unit),
            'is_multi_unit': product.is_multi_unit,
            'selling_price': float(product.selling_price),
            'cost_price': float(product.cost_price),
        })
    except Product.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Product not found'})


@login_required
def category_list(request):
    categories = Category.objects.all().prefetch_related('subcategories')
    return render(request, 'products/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created!')
            return redirect('products:category_list')
    else:
        form = CategoryForm()
    return render(request, 'products/category_form.html', {'form': form})


@login_required
def subcategories_by_category(request):
    category_id = request.GET.get('category_id')
    subcategories = Subcategory.objects.filter(category_id=category_id).values('id', 'name')
    return JsonResponse(list(subcategories), safe=False)


@login_required
def brand_list(request):
    brands = Brand.objects.all().select_related('manufacturer', 'subcategory')
    return render(request, 'products/brand_list.html', {'brands': brands})


@login_required
def brand_create(request):
    if request.method == 'POST':
        form = BrandForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Brand created successfully!')
            return redirect('products:brand_list')
    else:
        form = BrandForm()
    return render(request, 'products/brand_form.html', {'form': form, 'title': 'Create Brand'})


@login_required
def manufacturer_list(request):
    manufacturers = Manufacturer.objects.all()
    return render(request, 'products/manufacturer_list.html', {'manufacturers': manufacturers})


@login_required
def product_export_csv(request):
    """Export all active products as CSV."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="bemedics_products.csv"'
    response.write('\ufeff')  # BOM for Excel compatibility

    writer = csv.writer(response)
    writer.writerow([
        'Name', 'Barcode', 'SKU', 'Selling Price', 'Cost Price',
        'Alert Quantity', 'Brand', 'Subcategory', 'Manufacturer',
        'Is Prescription', 'Has Expiry', 'Is Active'
    ])

    products = Product.objects.filter(is_active=True).select_related('brand', 'subcategory', 'manufacturer')
    for p in products:
        writer.writerow([
            p.name,
            p.barcode,
            p.sku,
            float(p.selling_price),
            float(p.cost_price),
            p.alert_quantity,
            p.brand.name if p.brand else '',
            p.subcategory.name if p.subcategory else '',
            p.manufacturer.name if p.manufacturer else '',
            'Yes' if p.is_prescription_only else 'No',
            'Yes' if p.has_expiry else 'No',
            'Yes' if p.is_active else 'No',
        ])

    return response


@login_required
def product_import_csv(request):
    """Import products from CSV. Expects header: Name,Barcode,SKU,Selling Price,Cost Price,Alert Qty,Brand,Subcategory,Manufacturer"""
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a CSV file.')
            return render(request, 'products/product_import.html')

        # Read CSV
        decoded = csv_file.read().decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(decoded))

        imported = 0
        skipped = 0
        errors = []

        for row_num, row in enumerate(reader, start=2):
            name = row.get('Name', '').strip()
            barcode = row.get('Barcode', '').strip()
            sku = row.get('SKU', '').strip()

            if not name or not barcode or not sku:
                errors.append(f'Row {row_num}: Missing required fields (Name, Barcode, SKU)')
                skipped += 1
                continue

            # Check for duplicates
            if Product.objects.filter(barcode=barcode).exists():
                skipped += 1
                continue

            try:
                selling_price = float(row.get('Selling Price', 0))
                cost_price = float(row.get('Cost Price', 0))
                alert_qty = int(row.get('Alert Quantity', 10))
            except (ValueError, TypeError):
                errors.append(f'Row {row_num}: Invalid price or quantity')
                skipped += 1
                continue

            # Resolve foreign keys (create if not exists)
            brand_name = row.get('Brand', '').strip()
            sub_name = row.get('Subcategory', '').strip()
            mfg_name = row.get('Manufacturer', '').strip()

            # Create manufacturer if needed
            manufacturer = None
            if mfg_name:
                manufacturer, _ = Manufacturer.objects.get_or_create(
                    name=mfg_name
                )
            else:
                manufacturer, _ = Manufacturer.objects.get_or_create(name='Unknown')

            # Create subcategory & category if needed
            subcategory = None
            if sub_name:
                cat, _ = Category.objects.get_or_create(
                    name=sub_name.split('/')[0].strip() if '/' in sub_name else sub_name
                )
                subcategory, _ = Subcategory.objects.get_or_create(
                    name=sub_name,
                    category=cat
                )

            # Create brand if needed
            brand = None
            if brand_name:
                brand, _ = Brand.objects.get_or_create(
                    name=brand_name,
                    manufacturer=manufacturer,
                    defaults={'subcategory': subcategory or Subcategory.objects.first()}
                )

            # Create product
            Product.objects.create(
                name=name,
                barcode=barcode,
                sku=sku,
                selling_price=selling_price,
                cost_price=cost_price,
                alert_quantity=alert_qty,
                brand=brand or Brand.objects.first(),
                subcategory=subcategory or Subcategory.objects.first(),
                manufacturer=manufacturer,
                is_prescription_only=row.get('Is Prescription', 'No').strip().lower() in ('yes', 'true', '1'),
                has_expiry=row.get('Has Expiry', 'Yes').strip().lower() in ('yes', 'true', '1'),
            )
            imported += 1

        msg = f'Imported {imported} products.'
        if skipped:
            msg += f' Skipped {skipped} (duplicates or errors).'
        if errors:
            for err in errors[:5]:
                msg += f' {err}'
        messages.success(request, msg)
        return redirect('products:product_list')

    return render(request, 'products/product_import.html')
