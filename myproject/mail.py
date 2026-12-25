import os
import smtplib
from pathlib import Path
from email.message import EmailMessage

from dotenv import load_dotenv


# mail.pyと同じディレクトリにある.envを読み込む
load_dotenv(Path(__file__).resolve().with_name(".env"))

# メール設定
sender = os.getenv("sender")
password = os.getenv("password")


#引数の対象者にメールを1通送る
def send1_mail(user):
    if not sender or not password:
        raise RuntimeError(".envにsenderとpasswordを設定してください")

    receiver=user

    # メール作成
    msg = EmailMessage()
    msg["Subject"] = "テストメール"
    msg["From"] = sender
    msg["To"] = receiver
    msg.set_content("""安否確認システム

    http://d4.sdpl2.kki.yamanashi.ac.jp/

    本メールにお心当たりのない方は、お手数ですが、
    本メールを破棄していただきますようお願いいたします。
    """)

    # メール送信
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, password)
        smtp.send_message(msg)

    #print("送信完了")#テスト用


#引数で受け取ったメールアドレスのリスト全員にメールを送る
def send_mails(users):
    for user in users:
        try:
            send1_mail(user)
        except Exception:
            pass
