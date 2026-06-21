from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from .models import Product, Category, Subcategory, Brand, Manufacturer
from .forms import ProductForm, CategoryForm, BrandForm, ManufacturerForm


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
    data = [{'id': p.id, 'name': p.name, 'barcode': p.barcode, 'price': float(p.selling_price)} for p in products]
    return JsonResponse({'products': data})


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
