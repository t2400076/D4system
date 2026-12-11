from django.shortcuts import render, get_object_or_404
#from django.contrib.auth.mixins import LoginRequiredMixin#これがあるとログインが必須になる
#上は後で付け、必要に応じて管理差のみの物もつける#
from .models import CustomUser, Alerm_info, safety




# Create your views here.
def home(request):
    return render(request, 'common/home.html')


class UserList( ):
    model =CustomUser

    #発報対象のメールアドレス取得

    #ユーザの情報取得
    #def get_

    #ユーザ情報の表示
    def get(self, request):
        users = get_user_model().objects.all()
        return render(request, 'pages/employee_list.html', {'users': users})

class earthquake_Alert_list():
    model = Alerm_info

    #発報情報の登録

    #地震一覧の表示

    #発報情報の取得
    def get(self, request):
        alerts = Alerm_info.objects.all()
        return render(request, 'pages/earthquake_alert_list.html', {'alerts': alerts})


class safety_list():
    model = safety

    #安否回答の取得
    def get(self, request):
        safeties = safety.objects.all()
        return render(request, 'pages/safety_list.html', {'safeties': safeties})

    #回答を登録

    #回答内容確認

    #回答内容表示

    #未回答者取り出し

class no_anser():
    pass

    #未回答フォロー

    #未回答者表示

    #未回答フォロー時間変更


class mail_send():
    pass



