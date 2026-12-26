#定期実行のために必要
import os
import django

#定期実行スクリプトで Django を使うための初期設定
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")
django.setup()

from common.earthquake_get_info import get_alert_info, intensity_value
from common.models import Alerm_info, CustomUser
from myproject.mail import send_mails


# 発報対象の地震があるときだけ、全ユーザへメールを送りDBへ登録する。
alerts = get_alert_info()
if alerts:
    alert = alerts[0]
    mail_addresses = list(
        CustomUser.objects.filter(is_active=True).exclude(email="").values_list("email", flat=True)
    )
    send_mails(mail_addresses)
    Alerm_info.objects.create(
        earthquake_place_time=alert["origin_time"],
        earthquake_place=alert["hypocenter"] or alert["regions"][0]["area"],
        earthquake_seismic_intensity=intensity_value(alert["max_intensity"]),
    )

