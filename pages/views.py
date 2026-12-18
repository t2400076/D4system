from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from common.earthquake_get_info import EarthquakeFetchError, load_config, main_use
from common.models import Alerm_info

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

        if not errors:
            Alerm_info.objects.create(
                earthquake_place=place,
                earthquake_place_time=place_time,
                earthquake_seismic_intensity=intensity,
            )
            return redirect('earthquake_list')

    return render(request, 'pages/earthquake_register.html', {'errors': errors,'values': values,})

def employee_list(request):
    return render(request, 'pages/employee_list.html')

def employee_detail(request):
    return render(request, 'pages/employee_detail.html')

def notification_settings(request):
    return render(request, 'pages/notification_settings.html')

def login_page(request):
    return render(request, 'pages/login.html')
