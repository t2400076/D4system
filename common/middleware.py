
#from django.shortcuts import redirect
#from django.urls import reverse


#class LoginRequiredMiddleware:
    #def __init__(self, get_response):
        #self.get_response = get_response

    #def __call__(self, request):

        # ログイン画面はアクセスを許可
        #if request.path == reverse('login'):
            #return self.get_response(request)

        # 管理画面・静的ファイルは対象外
        #if (
            #request.path.startswith('/admin/')
            #or request.path.startswith('/static/')
            #or request.path.startswith('/media/')
        #):
            #return self.get_response(request)

        # ログインしていなければログイン画面へ
        #if not request.user.is_authenticated:
            #return redirect('login')

        #return self.get_response(request)

