from wsgiref.validate import validator
from django.core import validators
from django import forms
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError
from account.models import User, Address


class UserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(
        label="Password confirmation", widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ["phone"]

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = ["email", "password", "is_active", "is_admin"]


class LoginForm(forms.Form):
    phone = forms.CharField(label="Phone number", widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(label="password", widget=forms.PasswordInput(attrs={"class": "form-control"}))

class SignUpForm(forms.Form):
    phone = forms.CharField(widget=forms.TextInput(attrs={"class": "form-control"},), validators=[validators.MaxLengthValidator(11)])

class CheckOtpForm(forms.Form):
    code = forms.CharField(widget=forms.TextInput(attrs={"class": "form-control"},), validators=[validators.MaxLengthValidator(4)])

class AddressCreationForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ["fullname", "phone", "email", "address", "postal_code"]
        widgets = {
            'fullname': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        address = super().save(commit=False)
        if self.user:
            address.user = self.user
        if commit:
            address.save()
        return address


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'id': 'name',
        'placeholder': 'Your Name',
        'required': 'required',
        'data-validation-required-message': 'Please enter your name'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'id': 'email',
        'placeholder': 'Your Email',
        'required': 'required',
        'data-validation-required-message': 'Please enter your email'
    }))
    subject = forms.CharField(max_length=150, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'id': 'subject',
        'placeholder': 'Subject',
        'required': 'required',
        'data-validation-required-message': 'Please enter a subject'
    }))
    message = forms.CharField(widget=forms.Textarea(attrs={
        'class': 'form-control',
        'id': 'message',
        'rows': 8,
        'placeholder': 'Message',
        'required': 'required',
        'data-validation-required-message': 'Please enter your message'
    }))
