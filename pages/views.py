from django.shortcuts import render

# Create your views here.
def placeholder(request, title):
    return render(request, 'pages/placeholder.html', {
        'page_title': title,
    })
def safety_input(request):
    return render(request, 'pages/safety_input.html')

def safety_list(request):
    return render(request, 'pages/safety_list.html')

def safety_detail(request):
    return render(request, 'pages/safety_detail.html')

def safety_unanswered(request):
    return render(request, 'pages/safety_unanswered.html')

def earthquake_list(request):
    return render(request, 'pages/earthquake_list.html')

def earthquake_detail(request):
    return render(request, 'pages/earthquake_detail.html')

def employee_list(request):
    return render(request, 'pages/employee_list.html')

def employee_detail(request):
    return render(request, 'pages/employee_detail.html')

def notification_settings(request):
    return render(request, 'pages/notification_settings.html')

def login_page(request):
    return render(request, 'pages/login.html')