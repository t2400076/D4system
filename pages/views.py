from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from common.models import safety, Alerm_info
from common.models import CustomUser
from django.db.models import Q


# Create your views here.
def placeholder(request, title):
    return render(request, 'pages/placeholder.html', {
        'page_title': title,
    })
@login_required(login_url='login')
def safety_input(request):

    if request.method == 'POST':

        # 本人の安否
        person_choices = {
            'safe': 1,
            'minor': 2,
            'serious': 3,
        }

        # 家族の安否
        family_choices = {
            'safe': 1,
            'partial': 2,
            'all': 3,
            'unknown': 4,
        }

        person_safety = person_choices.get(
            request.POST.get('safety_status')
        )

        family_safety = family_choices.get(
            request.POST.get('family_status')
        )

        # 現在地
        location = request.POST.get('location')

        location_choices = {
            'home': '自宅',
            'work': '勤務先',
            'shelter': '避難所',
        }

        if location == 'other':
            place = request.POST.get('municipality')
        else:
            place = location_choices.get(location)

        # 入力内容の確認
        if person_safety is None or family_safety is None or not place:
            return render(request, 'pages/safety_input.html', {
                'error': '入力内容を確認してください。',
            })

        # 最新の地震情報を取得
        alert = Alerm_info.objects.order_by('-Alerm_id').first()

        # 地震情報が存在しない場合
        if alert is None:
            return render(request, 'pages/safety_input.html', {
                'error': '現在、地震情報が登録されていません。',
            })

        # 安否情報を保存（既存の回答があれば上書き）
        safety.objects.update_or_create(
            Alerm=alert,
            user=request.user,
            defaults={
                'belong': request.user.belong,
                'person_safety': person_safety,
                'family_safety': family_safety,
                'plase': place,
                }
                )

        return render(request, 'pages/safety_input.html', {
            'success': '安否情報を送信しました。',
        })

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
    keyword = request.GET.get('keyword', '')
    department = request.GET.get('department', '')

    employees = CustomUser.objects.all()

    # 社員番号・氏名で検索
    if keyword:
        employees = employees.filter(
            Q(username__icontains=keyword) |
            Q(first_name__icontains=keyword) |
            Q(last_name__icontains=keyword)
        )

    # 所属で検索
    if department:
        employees = employees.filter(belong=department)

    # DBに登録されている所属を取得
    departments = (
        CustomUser.objects
        .exclude(belong='')
        .values_list('belong', flat=True)
        .distinct()
    )

    return render(request, 'pages/employee_list.html', {
        'employees': employees,
        'keyword': keyword,
        'selected_department': department,
        'departments': departments,
    })

def employee_detail(request):
    employee_id = request.GET.get('id')

    employee = CustomUser.objects.filter(id=employee_id).first()

    if employee is None:
        return render(request, 'pages/employee_detail.html', {
            'error': '社員情報が見つかりません。',
        })

    return render(request, 'pages/employee_detail.html', {
        'employee': employee,
    })

def notification_settings(request):
    return render(request, 'pages/notification_settings.html')

def login_page(request):
    if request.method == 'POST':
        employee_id = request.POST.get('employee_id')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=employee_id,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('home')

        return render(request, 'pages/login.html', {
            'error': '社員番号またはパスワードが間違っています。'
        })

    return render(request, 'pages/login.html')