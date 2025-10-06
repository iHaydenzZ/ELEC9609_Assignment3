from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from .models import MFASecret, OTPCode

User = get_user_model()

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        max_length=254,
        help_text='Required. Enter a valid email address.'
    )
    first_name = forms.CharField(
        max_length=30,
        help_text='Required. Enter your full name.'
    )
    role = forms.ChoiceField(
        choices=User.Roles.choices,
        initial=User.Roles.PATIENT,
        help_text='Select your role.'
    )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'role', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Use email as username
        self.fields['email'].widget.attrs.update({'class': 'form-control'})
        self.fields['first_name'].widget.attrs.update({'class': 'form-control'})
        self.fields['role'].widget.attrs.update({'class': 'form-control'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']  # Use email as username
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.role = self.cleaned_data['role']
        if commit:
            user.save()
        return user

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email'

class MFAEnableForm(forms.Form):
    """Form for enabling MFA with TOTP"""
    token = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter 6-digit code',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        }),
        help_text='Enter the 6-digit code from your authenticator app'
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_token(self):
        token = self.cleaned_data.get('token')
        if not token.isdigit() or len(token) != 6:
            raise ValidationError('Token must be a 6-digit number')
        
        try:
            mfa_secret = self.user.mfa_secret
            if not mfa_secret.verify_token(token):
                raise ValidationError('Invalid token. Please check your authenticator app.')
        except MFASecret.DoesNotExist:
            raise ValidationError('MFA not set up. Please set up MFA first.')
        
        return token

class MFAVerifyForm(forms.Form):
    """Form for MFA verification during login"""
    token = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter 6-digit code',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        }),
        help_text='Enter the 6-digit code from your authenticator app'
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_token(self):
        token = self.cleaned_data.get('token')
        if not token.isdigit() or len(token) != 6:
            raise ValidationError('Token must be a 6-digit number')
        
        try:
            mfa_secret = self.user.mfa_secret
            if not mfa_secret.verify_token(token):
                raise ValidationError('Invalid token. Please check your authenticator app.')
        except MFASecret.DoesNotExist:
            raise ValidationError('MFA not configured for this account.')
        
        return token

class EmailOTPForm(forms.Form):
    """Form for email-based OTP verification"""
    otp_code = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter 6-digit OTP',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        }),
        help_text='Enter the 6-digit OTP sent to your email'
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_otp_code(self):
        otp_code = self.cleaned_data.get('otp_code')
        if not otp_code.isdigit() or len(otp_code) != 6:
            raise ValidationError('OTP must be a 6-digit number')
        
        try:
            otp = OTPCode.objects.filter(
                user=self.user,
                code=otp_code,
                is_used=False
            ).order_by('-created_at').first()
            
            if not otp or not otp.is_valid():
                raise ValidationError('Invalid or expired OTP code.')
            
            otp.mark_used()
        except OTPCode.DoesNotExist:
            raise ValidationError('Invalid OTP code.')
        
        return otp_code
