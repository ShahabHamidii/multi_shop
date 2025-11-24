from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.views import View
from django.http import JsonResponse
from django.contrib import messages
from account.form import LoginForm, SignUpForm, CheckOtpForm, AddressCreationForm, ContactForm
from random import randint
from .models import Otp, User, ContactMessage
from uuid import uuid4
from .utils import send_otp


class UserLogin(View):
    def get(self, request):
        form = LoginForm()
        # Get the 'next' parameter from the query string
        next_url = request.GET.get('next', '')
        return render(request, "account/login.html", {"form": form, "next": next_url})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            user = authenticate(username=cd["phone"], password=cd["password"])
            if user is not None:
                login(request, user)
                # Get next URL from POST or GET parameter
                next_url = request.POST.get("next") or request.GET.get("next")
                
                # Validate the URL to prevent open redirect vulnerabilities
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                else:
                    return redirect('home:home')
            else:
                form.add_error("phone", "invalid credentials")
        else:
            form.add_error("phone", "invalid data")

        return render(request, "account/login.html", {"form": form})


class SignUpView(View):
    def get(self, request):
        form = SignUpForm()
        return render(request, "account/signUp.html", {"form": form})

    def post(self, request):
        form = SignUpForm(request.POST)
        if form.is_valid():
            randcode = randint(1000, 9999)
            cd = form.cleaned_data
            token = str(uuid4())
            Otp.objects.create(phone=cd["phone"], code=randcode, token=token)
            send_otp(cd["phone"], randcode)
            print(randcode)
            return redirect(reverse("account:check-otp") + f'?token={token}')
        else:
            form.add_error("phone", "invalid data")

        return render(request, "account/signUp.html", {"form": form})


class CheckOtpView(View):
    def get(self, request):
        form = CheckOtpForm()
        return render(request, "account/checkotp.html", {"form": form})

    def post(self, request):
        token = (request.GET.get("token") or "").strip()
        form = CheckOtpForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            if Otp.objects.filter(code=cd["code"], token=token).exists():
                otp = Otp.objects.get(token=token)
                user, is_created = User.objects.get_or_create(phone=otp.phone)

                login(request, user)
                otp.delete()
                return redirect('/')
            else:
                form.add_error("code", "invalid code")

        else:
            form.add_error("code", "invalid data")

        return render(request, "account/checkotp.html", {"form": form})


class AddAddressView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return redirect('account:login')
        form = AddressCreationForm(user=request.user)
        return render(request, 'account/add_address.html', {'form': form})

    def post(self, request):
        if not request.user.is_authenticated:
            return redirect('account:login')
        form = AddressCreationForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('/')  # Redirect to home page after successful address creation
        return render(request, 'account/add_address.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect("/")


class ContactView(View):
    def get(self, request):
        initial = {}
        if request.user.is_authenticated:
            initial = {
                'name': request.user.fullname or request.user.phone,
                'email': request.user.email,
                'subject': '',
                'message': ''
            }
        form = ContactForm(initial=initial)
        return render(request, "account/contact.html", {"form": form})

    def post(self, request):
        form = ContactForm(request.POST)
        if form.is_valid():
            ContactMessage.objects.create(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                subject=form.cleaned_data['subject'],
                message=form.cleaned_data['message']
            )
            messages.success(request, "Your message has been sent.")
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"message": "success"})
            return redirect("account:contact")
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"errors": form.errors}, status=400)
        return render(request, "account/contact.html", {"form": form})
