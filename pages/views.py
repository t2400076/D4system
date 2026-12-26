from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from common.earthquake_get_info import (
    EarthquakeFetchError,
    is_alert_registered,
    load_config,
    main_use,
)
from common.models import Alerm_info
from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from common.models import CustomUser, Alerm_info, safety
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from common.models import safety, Alerm_info
from common.models import CustomUser
from django.db.models import Q
from django.contrib.auth.decorators import user_passes_test


def placeholder(request, title):
    return render(request, 'pages/placeholder.html', {'page_title': title})

    return render(request, 'pages/placeholder.html', {
        'page_title': title,
    })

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

        # 出社可否
        attendance_choices = {
                'possible': True,
                'difficult' : False,
                'undecided' : None,
        }

        can_go_work = attendance_choices.get(
                request.POST.get('attendance_status')
        )

        #コメント
        comment = request.POST.get('comment', '')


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
                'can_go_work' : can_go_work,
                'comment' : comment,
                'anser_time': timezone.now(),
                }
                )

        return render(request, 'pages/safety_input.html', {
            'success': '安否情報を送信しました。',
        })

    return render(request, 'pages/safety_input.html')


def get_alerts_and_selected(request):
    """直近14日間の発報一覧と選択発報を返す。"""
    now = timezone.now()
    alerts = Alerm_info.objects.filter(
        earthquake_place_time__gte=now - timedelta(days=14),
        earthquake_place_time__lte=now,
    ).order_by('-earthquake_place_time', '-Alerm_id')
    selected = alerts.first()
    raw_id = request.GET.get('alert_id') or request.POST.get('alert_id', '')
    if raw_id.isascii() and raw_id.isdecimal():
        candidate = alerts.filter(Alerm_id=int(raw_id)).first()
        if candidate is not None:
            selected = candidate
    return alerts, selected


def get_latest_answers(alert):
    """発報に対する各ユーザーの最新回答を辞書で返す。"""
    answers = {}
    if alert is not None:
        for answer in safety.objects.filter(Alerm=alert).order_by(
            '-anser_time', '-anser_id'
        ):
            if answer.user_id not in answers:
                answers[answer.user_id] = answer
    return answers


def safety_list(request):
    alerts, latest_alert = get_alerts_and_selected(request)
    users = CustomUser.objects.filter(is_active=True).order_by('id')
    answers = get_latest_answers(latest_alert)

    safeties = []
    total_users = 0
    answered_users = 0
    unanswered_users = 0
    if latest_alert:
        for user in users:
            total_users += 1
            answer = answers.get(user.id)

            if answer is None:
                unanswered_users += 1

                safeties.append({
                    'user': user,
                    'person_safety': None,
                    'family_safety': None,
                    'plase': '-',
                    'anser_time': None,
                    'answer': None,
                })
                continue

            answered_users += 1
            
            safeties.append({
                'user': user,
                'person_safety': answer.person_safety,    
                'family_safety': answer.family_safety,
                'plase': answer.plase,
                'anser_time': answer.anser_time,
                'answer': answer,
            })

    answer_rate = round(answered_users / total_users * 100, 1) if total_users else 0
    # 安否状況別の人数を集計
    safe_count = 0
    injured_count = 0
    unknown_count = 0

    for item in safeties:

        person = item['person_safety']
        family = item['family_safety']

       # 負傷を優先
        if person in [2, 3] or family in [2, 3]:
            injured_count += 1

        # 本人・家族ともに無事
        elif person == 1 and family == 1:
            safe_count += 1

        # それ以外
        else:
            unknown_count += 1

    # 横棒グラフの割合（回答済み人数を基準）
    if answered_users > 0:
        safe_rate = round(safe_count / answered_users * 100, 1)
        injured_rate = round(injured_count / answered_users * 100, 1)
        unknown_rate = round(unknown_count / answered_users * 100, 1)
    else:
        safe_rate = 0
        injured_rate = 0
        unknown_rate = 0

    keyword = request.GET.get('keyword', '').strip()
    status = request.GET.get('status', '')

    # 選択された所属を取得
    department = request.GET.get('department', '')

#    所属一覧をDBから取得
    departments = (
        CustomUser.objects
        .filter(is_active=True)
        .exclude(belong='')
        .values_list('belong', flat=True)
        .distinct()
        .order_by('belong')
    )

    if keyword:
        filtered = []
        for item in safeties:
            user = item['user']
            name_match = any(
                keyword.casefold() in text.casefold()
                for text in (
                    user.username, user.first_name, user.last_name,
                    f'{user.last_name} {user.first_name}',
                    f'{user.last_name}{user.first_name}',
                )
            )
            number_match = (
                keyword.isascii() and keyword.isdecimal()
                and int(keyword) == user.id
            )
            if name_match or number_match:
                filtered.append(item)
        safeties = filtered

    # 所属による絞り込み
    if department:
        safeties = [
            item for item in safeties
            if item['user'].belong == department
        ]

    if status == 'safe':
        safeties = [item for item in safeties if item['person_safety'] == 1 and item['family_safety'] == 1]
    elif status == 'injured':
        safeties = [item for item in safeties if item['person_safety'] in (2, 3) or item['family_safety'] in (2, 3)]
    elif status == 'unknown':
        safeties = [
            item for item in safeties
            if (
                item['person_safety'] not in [2, 3]
                and item['family_safety'] not in [2, 3]
                and not (
                    item['person_safety'] == 1
                    and item['family_safety'] == 1
                )
            )
        ]

    return render(request, 'pages/safety_list.html', {
        'safeties': safeties,
        'keyword': keyword,
        'status': status,
        'total_users': total_users,
        'answered_users': answered_users,
        'unanswered_users': unanswered_users,
        'answer_rate': answer_rate,
        'latest_alert': latest_alert,
        'alerts': alerts,
        'selected_alert_id': latest_alert.Alerm_id if latest_alert else None,
        'departments': departments,
        'selected_department': department,
        'safe_count': safe_count,
        'injured_count': injured_count,
        'unknown_count': unknown_count,
        'safe_rate': safe_rate,
        'injured_rate': injured_rate,
        'unknown_rate': unknown_rate,
    })


def safety_detail(request):
    # 最新の地震情報を取得
    alert = Alerm_info.objects.order_by('-Alerm_id').first()

    # ログイン中のユーザーの安否情報を取得
    safety_data = None

    if alert is not None:
        safety_data = safety.objects.filter(
            Alerm=alert,
            user=request.user
        ).first()

    return render(request, 'pages/safety_detail.html', {
        'safety': safety_data,
    })


def safety_unanswered(request):
    alerts, selected_alert = get_alerts_and_selected(request)
    keyword = request.GET.get('keyword', '').strip()
    users = list(CustomUser.objects.filter(is_active=True).order_by('id')) if selected_alert else []
    answers = get_latest_answers(selected_alert)
    selected_users = request.POST.getlist('selected_users')

    # 選択された所属を取得
    department = request.GET.get('department', '')

    # DBに登録されている所属一覧を取得
    departments = (
        CustomUser.objects
        .filter(is_active=True)
        .exclude(belong='')
        .values_list('belong', flat=True)
        .distinct()
        .order_by('belong')
    )


    # 「未回答」は選択した発報への回答レコードがないユーザー
    unanswered_users = [user for user in users if user.id not in answers]
    total_users = len(users)
    unanswered_count = len(unanswered_users)
    # 回答率は回答レコードが存在する人数を基準とする
    answered_count = total_users - unanswered_count
    answer_rate = round(answered_count / total_users * 100, 1) if total_users else 0
    notification_message = None
    notification_error = None

    # 検索は表示行だけに適用。集計値は全対象社員が基準
    if keyword:
        filtered = []
        for user in unanswered_users:
            name_match = any(
                keyword.casefold() in text.casefold()
                for text in (
                    user.username, user.first_name, user.last_name,
                    f'{user.last_name} {user.first_name}',
                    f'{user.last_name}{user.first_name}',
                )
            )
            number_match = (
                keyword.isascii() and keyword.isdecimal()
                and int(keyword) == user.id
            )
            if name_match or number_match:
                filtered.append(user)
        unanswered_users = filtered

    # 所属による絞り込み
    if department:
        unanswered_users = [
            user for user in unanswered_users
            if user.belong == department
        ]

    if request.method == 'POST':
        
        selected_ids = request.POST.getlist('selected_users')

        valid_ids = [
            int(user_id)
            for user_id in selected_ids
            if user_id.isascii() and user_id.isdecimal()
        ]

        selected_employees = CustomUser.objects.filter(
            id__in=valid_ids,
            is_active=True
        )

        # 未回答者だけを通知対象にする
        selected_employees = [
            user for user in selected_employees
            if user.id not in answers
        ]

        mail_addresses = [
            user.email for user in selected_employees
            if user.email
        ]
        if not mail_addresses:
            notification_error = 'メールアドレスが登録された送信対象者がいません。'
        else:
            try:
                from myproject.mail import send_mails

                send_mails(mail_addresses)
                notification_message = f'{len(mail_addresses)}名に通知メールを送信しました。'
            except Exception:
                notification_error = '通知メールの送信に失敗しました。'

    return render(request, 'pages/safety_unanswered.html', {
        'alerts': alerts,
        'selected_alert': selected_alert,
        'selected_alert_id': selected_alert.Alerm_id if selected_alert else None,
        'keyword': keyword,
        'unanswered_users': unanswered_users,
        'total_users': total_users,
        'unanswered_count': unanswered_count,
        'answered_count': answered_count,
        'answer_rate': answer_rate,
        'departments': departments,
        'selected_department': department,
        'notification_message': notification_message,
        'notification_error': notification_error,
    })


def earthquake_list(request):
    # リクエストごとにplace.jsonを読み直す
    places = load_config().get('regions', [])
    #地震情報の取得
    try:
        earthquakes = main_use()
    except EarthquakeFetchError:
        earthquakes = []

    #地域ごとの震度
    intensity_by_place = {}
    for earthquake in earthquakes:
        for region in earthquake.get('regions', []):
            key = (region.get('prefecture'), region.get('city'))
            intensity_by_place.setdefault(
                key,
                region.get('intensity_label') or region.get('intensity') or '不明',
            )

    #地震情報と地域情報の処理
    places = [
        {**place, 'intensity_label': intensity_by_place.get(
            (place.get('prefecture'), place.get('city')), '不明'
        )}
        for place in places
    ]
    return render(request, 'pages/earthquake_list.html', {'places': places,})

#発報詳細の入力(仮)
def earthquake_register(request):
    errors = []
    values = request.POST if request.method == 'POST' else {}

    if request.method == 'POST':
        place = values.get('earthquake_place', '').strip()
        place_time = parse_datetime(values.get('earthquake_place_time', ''))
        intensity_text = values.get('earthquake_seismic_intensity', '').strip()

        if not place:
            errors.append('震源地を入力してください。')
        if place_time is None:
            errors.append('発生日時を入力してください。')
        elif timezone.is_naive(place_time):
            place_time = timezone.make_aware(place_time)

        try:
            intensity = float(intensity_text)
            if not intensity.is_integer() or not 0 <= intensity <= 7:
                raise ValueError
            intensity = int(intensity)
        except ValueError:
            errors.append('震度は0から7までの整数で入力してください。')
            intensity = None

        #地震重複時の処理
        if place_time is not None and not errors and is_alert_registered(place_time):
            errors.append('同じ発生日時（秒まで）の地震情報は登録できません。')

        if not errors:
            Alerm_info.objects.create(
                earthquake_place=place,
                earthquake_place_time=place_time,
                earthquake_seismic_intensity=intensity,
            )
            return redirect('earthquake_list')

    return render(request, 'pages/earthquake_register.html', {'errors': errors,'values': values,})

def earthquake_detail(request):
    return render(request, 'pages/earthquake_detail.html')

#@user_passes_test(lambda user: user.is_staff, login_url='home')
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

#@user_passes_test(lambda user: user.is_staff, login_url='home')
def employee_detail(request):
    employee_id = request.GET.get('id')

    employee = CustomUser.objects.filter(id=employee_id).first()

    if employee is None:
        return render(request, 'pages/employee_detail.html', {
            'error': '社員情報が見つかりません。',
        })

    # 最新の地震情報を取得
    alerts, latest_alert = get_alerts_and_selected(request)

    # 対象社員の最新の安否情報を取得
    safety_data = None

    if latest_alert is not None:
        safety_data = safety.objects.filter(
            Alerm=latest_alert,
            user=employee
        ).order_by('-anser_time', '-anser_id').first()

    return render(request, 'pages/employee_detail.html', {
        'employee': employee,
        'safety': safety_data,
        'latest_alert': latest_alert,
    })


#@user_passes_test(lambda user: user.is_staff, login_url='home')
def employee_add(request):

    if request.method == 'POST':
        employee_id = request.POST.get('employee_id', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        email = request.POST.get('email', '').strip()
        belong = request.POST.get('belong', '').strip()
        address = request.POST.get('address', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        password = request.POST.get('password', '')
        is_staff = request.POST.get('is_staff') == 'True'

        # 必須項目の確認
        if not all([
            employee_id, last_name, first_name,
            belong, password
        ]):
            return render(request, 'pages/employee_add.html', {
                'error': '必須項目を入力してください。',
            })

        # 社員番号の重複確認
        if CustomUser.objects.filter(username=employee_id).exists():
            return render(request, 'pages/employee_add.html', {
                'error': 'この社員番号は既に登録されています。',
            })

        # 社員情報を登録
        employee = CustomUser(
            username=employee_id,
            last_name=last_name,
            first_name=first_name,
            email=email,
            belong=belong,
            address=address,
            phone_number=phone_number,
            is_staff=is_staff,
        )

        # パスワードを安全に保存
        employee.set_password(password)
        employee.save()

        return redirect('employee_list')

    return render(request, 'pages/employee_add.html')


#@user_passes_test(lambda user: user.is_staff, login_url='home')
def employee_edit(request, employee_id):

    employee = CustomUser.objects.filter(id=employee_id).first()

    if employee is None:
        return redirect('employee_list')

    if request.method == 'POST':
        employee_id_number = request.POST.get('employee_id', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        email = request.POST.get('email', '').strip()
        belong = request.POST.get('belong', '').strip()
        address = request.POST.get('address', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        password = request.POST.get('password', '')

        # 必須項目の確認
        if not all([employee_id_number, last_name, first_name, belong]):
            return render(request, 'pages/employee_edit.html', {
                'employee': employee,
                'error': '必須項目を入力してください。',
            })

        # 社員番号の重複確認（自分自身は除外）
        if CustomUser.objects.filter(
            username=employee_id_number
        ).exclude(id=employee.id).exists():
            return render(request, 'pages/employee_edit.html', {
                'employee': employee,
                'error': 'この社員番号は既に使用されています。',
            })

        # 社員情報を更新
        employee.username = employee_id_number
        employee.last_name = last_name
        employee.first_name = first_name
        employee.email = email
        employee.belong = belong
        employee.address = address
        employee.phone_number = phone_number

        # 管理者権限を更新
        employee.is_staff = request.POST.get('is_staff') == 'True'

        # パスワードが入力された場合だけ変更
        if password:
            employee.set_password(password)

        employee.save()

        return redirect('employee_list')

    return render(request, 'pages/employee_edit.html', {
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

