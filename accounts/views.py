from django.shortcuts import render
from django.http import HttpResponse

# Create your views here.
def index(request):
    # return render(request, template_name="")
    # return HttpResponse("index")
    return render(request, template_name="templates/dashboard/index.html")

def login(request):
    return render(request, template_name="templates/auth/login.html")

def register(request):
    return render(request, template_name="templates/auth/register.html")

def logout(request):
    return HttpResponse("logout")