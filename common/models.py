from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.conf import settings  # 追加

# Create your models here.

#デフォルトのユーザ保存を改良する    
class CustomUserManager(UserManager):
    pass
    #各ユーザのmailの取得

    #user追加(テストを行うために必要になる)

class CustomUser(AbstractUser):
    #すでにある id,username,first_name,last_name,email,password,last_login,is_superuser,is_staff,is_active,date_joined,groups,user_permissions
    phone_number = models.CharField(max_length=20,blank=True,)#電話番号
    address = models.CharField(max_length=128, blank =True)#住所
    belong =  models.CharField(max_length=64, blank =True)#所属
    
    #残りはデフォルトの機能を使用する
    objects = CustomUserManager()

    def __str__(self):
        return self.username

#発報情報
class Alerm_info(models.Model):
    Alerm_id = models.AutoField(primary_key=True)#発報情報のid
    earthquake_place_time = models.DateTimeField(blank =True, null=True)#地震の発生時間
    earthquake_place = models.CharField(max_length=128, blank =True)#地震の発生場所
    earthquake_seismic_intensity = models.FloatField(blank =True, null=True)#地震の震度

    #地震発生の取得

    #手動登録の関数

    #地震内容の取得


#安否回答
class safety(models.Model):
    anser_id = models.AutoField(primary_key=True)#回答のid
    Alerm = models.ForeignKey( Alerm_info, on_delete=models.PROTECT)#発報情報ID
    user= models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)#回答者のユーザid
    belong =  models.CharField(max_length=64, blank =False)#所属

    person_safety = models.IntegerField(
        choices=[
        (0, "未回答"),
        (1, "無事"),
        (2, "軽傷"),
        (3, "重症"),
    ],
    default=0
    )#本人安否
    family_safety = models.IntegerField(
        choices=[
        (0, "未回答"),
        (1, "全員無事"),
        (2, "一部に被害あり"),
        (3, "全員に被害あり"),
        (4, "確認できない"),
    ])#家族安否

    plase = models.CharField(max_length=64, blank =False,default ="")#安否回答者の現在地
    can_go_work = models.BooleanField(blank =False,default=None,null=True)#出勤可能かどうか
    comment = models.TextField(blank=True, default="")  # コメント
    anser_time = models.DateTimeField(auto_now_add=True)#回答時間


    #安否確認の回答（入力）

    #回答項目の表示（必要だったら）

    #管理者による安否登録

    #回答内容確認

#上記までがDBに入れる3つ




