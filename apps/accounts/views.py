from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import User
from .forms import UserCreationForm, UserEditForm

def is_owner(user):
    return user.is_authenticated and (user.is_owner or user.role == 'owner')

@login_required
def profile(request):
    return render(request, 'accounts/profile.html', {'user_obj': request.user})

@login_required
@user_passes_test(is_owner)
def user_list(request):
    users = User.objects.all().select_related('branch')
    return render(request, 'accounts/user_list.html', {'users': users})

@login_required
@user_passes_test(is_owner)
def user_create(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, f'User {user.username} created successfully!')
            return redirect('accounts:user_list')
    else:
        form = UserCreationForm()
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Create User'})

@login_required
@user_passes_test(is_owner)
def user_edit(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully!')
            return redirect('accounts:user_list')
    else:
        form = UserEditForm(instance=user_obj)
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Edit User'})

@login_required
@user_passes_test(is_owner)
def user_toggle_active(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    user_obj.is_active = not user_obj.is_active
    user_obj.save()
    messages.info(request, f'User {user_obj.username} {"activated" if user_obj.is_active else "deactivated"}')
    return redirect('accounts:user_list')
