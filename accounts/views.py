# accounts/views.py
import json
import logging
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import get_user_model, authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import EmailValidator
from django.contrib.auth.password_validation import validate_password
from django.views.decorators.csrf import csrf_exempt
from common.responses import ok, err
from common.exceptions import DomainError, E_VALIDATION, E_AUTH_REQUIRED, E_CONFLICT
from .forms import CustomUserCreationForm, CustomAuthenticationForm, MFAEnableForm, MFAVerifyForm, EmailOTPForm
from .models import MFASecret, OTPCode

logger = logging.getLogger(__name__)
User = get_user_model()

def _json_body(request):
    """Parse JSON body safely; return dict or raise."""
    try:
        if not request.body:
            return {}
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        raise DomainError(E_VALIDATION, "Invalid JSON", status=400)

def _require_fields(data: dict, fields: list[str]):
    """Ensure required fields exist and are non-empty."""
    missing = [f for f in fields if not data.get(f)]
    if missing:
        raise DomainError(E_VALIDATION, f"Missing fields: {', '.join(missing)}", status=400)

@ensure_csrf_cookie  # 给前端设置 csrftoken Cookie，方便后续 AJAX 带上 CSRF 头
@require_GET
def ping(request):
    return ok({"service": "dental", "version": "0.1"})

@csrf_exempt
@require_POST
def register(request):
    data = _json_body(request)
    _require_fields(data, ["name", "email", "password"])

    name = data["name"].strip()
    email = data["email"].strip().lower()
    password = data["password"]

    # 1) email 格式校验
    EmailValidator()(email)

    # 2) 唯一性校验（用户名我们直接用 email，简单清晰）
    if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
        raise DomainError(E_CONFLICT, "Email already registered", status=409)

    # 3) 密码复杂度（使用你在 settings 里配置的 AUTH_PASSWORD_VALIDATORS）
    #    传入“候选用户”以启用相似度校验等
    cand = User(username=email, email=email, first_name=name)
    try:
        validate_password(password, user=cand)
    except DjangoValidationError as e:
        # e.messages 是一个字符串列表
        return err(E_VALIDATION, "; ".join(e.messages), status=400)

    # 4) 创建用户（默认角色 PATIENT；accounts.User 中 role 有默认值）
    user = User.objects.create_user(username=email, email=email, password=password, first_name=name)

    logger.info("New user registered: %s", user.username)
    return ok({"id": user.id, "username": user.username, "email": user.email, "role": user.role}, status=201)

@require_POST
def login(request):
    data = _json_body(request)
    _require_fields(data, ["email", "password"])

    email = data["email"].strip().lower()
    password = data["password"]

    # 我们把 username 直接等于 email
    user = authenticate(request, username=email, password=password)
    if not user:
        # 避免泄露具体是邮箱不存在还是密码错误
        return err(E_VALIDATION, "Invalid credentials", status=400)

    auth_login(request, user)
    logger.info("User logged in: %s", user.username)
    return ok({"id": user.id, "username": user.username, "email": user.email, "role": user.role})

@require_POST
def logout(request):
    if not request.user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    auth_logout(request)
    return ok({"message": "Logged out"})

@require_GET
def me(request):
    if not request.user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    u = request.user
    return ok({"id": u.id, "username": u.username, "email": u.email, "role": getattr(u, "role", None)})

# Template-based views for web interface
def register_view(request):
    """Template-based registration view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Account created successfully for {user.email}')
            auth_login(request, user)
            return redirect('dashboard:index')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    """Template-based login view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('dashboard:index')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    """Template-based logout view"""
    auth_logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('accounts:login')

@login_required
def profile_view(request):
    """User profile view"""
    return render(request, 'accounts/profile.html', {'user': request.user})

# MFA Views
@login_required
def mfa_setup(request):
    """Setup MFA for user"""
    try:
        mfa_secret = request.user.mfa_secret
    except MFASecret.DoesNotExist:
        mfa_secret = MFASecret.objects.create(user=request.user)
        mfa_secret.generate_secret()
        mfa_secret.save()
    
    if request.method == 'POST':
        form = MFAEnableForm(request.user, request.POST)
        if form.is_valid():
            mfa_secret.is_enabled = True
            mfa_secret.save()
            messages.success(request, 'MFA has been enabled successfully!')
            return redirect('accounts:profile')
    else:
        form = MFAEnableForm(request.user)
    
    return render(request, 'accounts/mfa_setup.html', {
        'form': form,
        'mfa_secret': mfa_secret,
        'qr_code_url': mfa_secret.get_qr_code_url()
    })

@login_required
def mfa_disable(request):
    """Disable MFA for user"""
    if request.method == 'POST':
        try:
            mfa_secret = request.user.mfa_secret
            mfa_secret.delete()
            messages.success(request, 'MFA has been disabled successfully!')
        except MFASecret.DoesNotExist:
            messages.info(request, 'MFA was not enabled.')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/mfa_disable.html')

def mfa_verify(request):
    """MFA verification during login"""
    if not request.user.is_authenticated:
        return redirect('accounts:login')
    
    # Check if user has MFA enabled
    try:
        mfa_secret = request.user.mfa_secret
        if not mfa_secret.is_enabled:
            return redirect('dashboard:index')
    except MFASecret.DoesNotExist:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = MFAVerifyForm(request.user, request.POST)
        if form.is_valid():
            mfa_secret.last_used = timezone.now()
            mfa_secret.save()
            messages.success(request, 'MFA verification successful!')
            return redirect('dashboard:index')
    else:
        form = MFAVerifyForm(request.user)
    
    return render(request, 'accounts/mfa_verify.html', {'form': form})

def send_email_otp(request):
    """Send OTP via email (placeholder - would need email backend)"""
    if request.method == 'POST':
        user_email = request.POST.get('email')
        try:
            user = User.objects.get(email=user_email)
            # Create OTP code
            otp = OTPCode.objects.create(user=user)
            
            # In a real implementation, you would send email here
            # For now, we'll just log it
            logger.info(f"OTP for {user.email}: {otp.code}")
            
            messages.info(request, f'OTP sent to {user.email}. Code: {otp.code} (for testing)')
            return redirect('accounts:verify_email_otp', user_id=user.id)
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
    
    return render(request, 'accounts/send_email_otp.html')

def verify_email_otp(request, user_id):
    """Verify email OTP"""
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('accounts:login')
    
    if request.method == 'POST':
        form = EmailOTPForm(user, request.POST)
        if form.is_valid():
            auth_login(request, user)
            messages.success(request, 'Login successful!')
            return redirect('dashboard:index')
    else:
        form = EmailOTPForm(user)
    
    return render(request, 'accounts/verify_email_otp.html', {'form': form, 'user': user})
