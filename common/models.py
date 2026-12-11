from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager

# Create your models here.

#デフォルトのユーザ保存を改良する    
class CustomUserManager(UserManager):
    pass
class CustomUser(AbstractUser):
    #すでにある id,username,first_name,last_name,email,password,last_login,is_superuser,is_staff,is_active,date_joined,groups,user_permissions
    phone_number = models.CharField(max_length=20,blank=True)#電話番号
    address = models.CharField(max_length=128, blank =True)#住所
    belong =  models.CharField(max_length=64, blank =True)#所属
    #残りはデフォルトの機能を使用する
    def __str__(self):
        return self.username
        
    #ユーザ登録機能などもテストのために必要





