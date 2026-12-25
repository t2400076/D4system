#定期実行のために必要
import os
import django

#定期実行スクリプトで Django を使うための初期設定
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")
django.setup()

from common.earthquake_get_info import get_alert_info
from common.models import CustomUser
from myproject.mail import send_mails


# 発報対象の地震があるときだけ、全ユーザへメールを送る。
if get_alert_info():
    #全ユーザにメールを送る
    mail_addresses = list(CustomUser.objects.exclude(email="").values_list("email", flat=True))#後で変更するかも
    send_mails(mail_addresses)

