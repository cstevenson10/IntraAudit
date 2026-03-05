from django.shortcuts import render

def home(request):
    return render(request, 'home/home.html')

def demo(request):
    return render(request, 'home/demo.html')