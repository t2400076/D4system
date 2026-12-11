from django.shortcuts import render, get_object_or_404
#from django.contrib.auth.mixins import LoginRequiredMixin#これがあるとログインが必須になる
#上は後で付け、必要に応じて管理差のみの物もつける#
from .models import CustomUser




# Create your views here.
def home(request):
    return render(request, 'common/home.html')


class UserList( ):
    model =CustomUser

    #発報対象のメールアドレス取得
    #def get = user_mail_list(self):
        #return

    #ユーザの情報取得
    #def get_

    #ユーザ情報の表示
    def get(self, request):
        users = get_user_model().objects.all()
        return render(request, 'pages/employee_list.html', {'users': users})
