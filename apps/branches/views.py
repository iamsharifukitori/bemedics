from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Branch
from .forms import BranchForm

def is_owner(user):
    return user.is_authenticated and (user.is_owner or user.role == 'owner')

@login_required
@user_passes_test(is_owner)
def branch_list(request):
    branches = Branch.objects.all()
    return render(request, 'branches/branch_list.html', {'branches': branches})

@login_required
@user_passes_test(is_owner)
def branch_create(request):
    if request.method == 'POST':
        form = BranchForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Branch created successfully!')
            return redirect('branches:branch_list')
    else:
        form = BranchForm()
    return render(request, 'branches/branch_form.html', {'form': form, 'title': 'Create Branch'})

@login_required
@user_passes_test(is_owner)
def branch_edit(request, pk):
    branch = get_object_or_404(Branch, pk=pk)
    if request.method == 'POST':
        form = BranchForm(request.POST, instance=branch)
        if form.is_valid():
            form.save()
            messages.success(request, 'Branch updated successfully!')
            return redirect('branches:branch_list')
    else:
        form = BranchForm(instance=branch)
    return render(request, 'branches/branch_form.html', {'form': form, 'title': 'Edit Branch'})

@login_required
@user_passes_test(is_owner)
def branch_toggle_active(request, pk):
    branch = get_object_or_404(Branch, pk=pk)
    branch.is_active = not branch.is_active
    branch.save()
    messages.info(request, f'Branch {branch.name} {"activated" if branch.is_active else "deactivated"}')
    return redirect('branches:branch_list')
