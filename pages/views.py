from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from common.models import CustomUser, Alerm_info, safety


# 共通の仮画面
def placeholder(request, title):
    return render(request, 'pages/placeholder.html', {'page_title': title})


def safety_input(request):
    return render(request, 'pages/safety_input.html')


def safety_list(request):
    # 直近2週間の発報一覧
    now = timezone.now()
    two_weeks_ago = now - timedelta(days=14)
    alerts = Alerm_info.objects.filter(
        earthquake_place_time__gte=two_weeks_ago,
        earthquake_place_time__lte=now,
    ).order_by('-earthquake_place_time', '-Alerm_id')

    # 選択された発報を使用。初期表示は最新の発報
    selected_alert_id = request.GET.get('alert_id', '')
    latest_alert = alerts.first()
    if selected_alert_id.isascii() and selected_alert_id.isdecimal():
        selected_alert = alerts.filter(Alerm_id=int(selected_alert_id)).first()
        if selected_alert is not None:
            latest_alert = selected_alert

    # 対象者は暫定的に有効なユーザー全員
    users = CustomUser.objects.filter(is_active=True).order_by('id')

    # 選択した発報について社員ごとの最新回答を取得
    answers = {}
    if latest_alert:
        for answer in safety.objects.filter(Alerm=latest_alert).order_by(
            '-anser_time', '-anser_id'
        ):
            if answer.user_id not in answers:
                answers[answer.user_id] = answer

    safeties = []
    total_users = 0
    answered_users = 0
    unanswered_users = 0

    # 発報がなければ対象一覧を空にする
    if latest_alert:
        for user in users:
            total_users += 1
            answer = answers.get(user.id)
            if answer and answer.person_safety != 0:
                answered_users += 1
            else:
                unanswered_users += 1

            safeties.append({
                'user': user,
                'person_safety': answer.person_safety if answer else 0,
                'family_safety': answer.family_safety if answer else 0,
                'plase': answer.plase if answer else '-',
                'anser_time': answer.anser_time if answer else None,
                'answer': answer,
            })

    answer_rate = (
        round(answered_users / total_users * 100, 1) if total_users else 0
    )

    keyword = request.GET.get('keyword', '').strip()
    status = request.GET.get('status', '')

    # 社員番号・氏名検索
    if keyword:
        filtered = []
        for item in safeties:
            user = item['user']
            full_name = f'{user.last_name} {user.first_name}'
            full_name_no_space = f'{user.last_name}{user.first_name}'
            name_match = any(
                keyword.lower() in text.lower()
                for text in [
                    user.username,
                    user.first_name,
                    user.last_name,
                    full_name,
                    full_name_no_space,
                ]
            )
            number_match = (
                keyword.isascii()
                and keyword.isdecimal()
                and int(keyword) == user.id
            )
            if name_match or number_match:
                filtered.append(item)
        safeties = filtered

    # 本人または家族に被害がある場合は「負傷」
    if status == 'safe':
        safeties = [
            item for item in safeties
            if item['person_safety'] == 1 and item['family_safety'] == 1
        ]
    elif status == 'injured':
        safeties = [
            item for item in safeties
            if item['person_safety'] in [2, 3]
            or item['family_safety'] in [2, 3]
        ]
    elif status == 'unknown':
        safeties = [
            item for item in safeties
            if item['answer'] is not None
            and item['person_safety'] == 0
        ]
    elif status == 'unanswered':
        safeties = [item for item in safeties if item['answer'] is None]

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
    })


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