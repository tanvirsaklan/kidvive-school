from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
from core.models import User, StudentProfile, ParentProfile

def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json'

def get_role_dashboard_url(user):
    if user.role == User.Role.ADMIN:
        return reverse('admin_dashboard')
    elif user.role == User.Role.TEACHER:
        return reverse('teacher_dashboard')
    elif user.role == User.Role.STUDENT:
        return reverse('student_dashboard')
    elif user.role == User.Role.PARENT:
        return reverse('parent_dashboard')
    return reverse('login')

def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_role_dashboard_url(request.user))

    next_url = request.GET.get('next', '')

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # Try username or email matching
        user = authenticate(request, username=identifier, password=password)
        if not user:
            try:
                user_obj = User.objects.get(email__iexact=identifier)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            if not user.is_approved:
                msg = "Your account is pending admin approval. Please wait for an administrator to verify your account."
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': msg})
                messages.warning(request, msg)
                return render(request, 'auth/login.html', {'next': next_url})

            login(request, user)
            target_url = next_url if next_url else get_role_dashboard_url(user)
            if is_ajax(request):
                return JsonResponse({'success': True, 'redirect_url': target_url})
            return redirect(target_url)
        else:
            msg = "Invalid email/username or password."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)

    return render(request, 'auth/login.html', {'next': next_url})


def register_view(request):
    if request.user.is_authenticated:
        return redirect(get_role_dashboard_url(request.user))

    next_url = request.GET.get('next', '')

    if request.method == 'POST':
        role = request.POST.get('role', 'STUDENT')
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        parent_email = request.POST.get('parent_email', '').strip().lower()
        child_email = request.POST.get('child_email', '').strip().lower()

        if not name or not email or not password:
            msg = "Please fill in all required fields."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return render(request, 'auth/register.html', {'next': next_url})

        if password != confirm_password:
            msg = "Passwords do not match."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return render(request, 'auth/register.html', {'next': next_url})

        if User.objects.filter(email__iexact=email).exists():
            msg = "An account with this email already exists."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return render(request, 'auth/register.html', {'next': next_url})

        # Generate unique username from email
        username = email.split('@')[0]
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        first_name = name.split(' ')[0]
        last_name = ' '.join(name.split(' ')[1:]) if ' ' in name else ''

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
            is_approved=False
        )

        if role == User.Role.STUDENT:
            StudentProfile.objects.create(user=user, parent_email_input=parent_email)
        elif role == User.Role.PARENT:
            ParentProfile.objects.create(user=user, child_email_input=child_email)

        success_msg = "Registration successful! Your account is pending admin approval."
        target_login = f"{reverse('login')}?next={next_url}" if next_url else reverse('login')
        
        if is_ajax(request):
            messages.success(request, success_msg)
            return JsonResponse({'success': True, 'redirect_url': target_login})

        messages.success(request, success_msg)
        return redirect(target_login)

    return render(request, 'auth/register.html', {'next': next_url})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


def forgot_password_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        msg = "If an account with that email exists, password reset instructions have been sent."
        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg})
        messages.success(request, msg)
        return redirect('login')
    return render(request, 'auth/forgot_password.html')
