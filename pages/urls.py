
from django.urls import path
from . import views

urlpatterns = [
    # 安否確認
    path('safety/input/', views.safety_input, name='safety_input'),
    path('safety/list/', views.safety_list, name='safety_list'),
    path('safety/detail/', views.safety_detail, name='safety_detail'),
    path('safety/unanswered/', views.safety_unanswered, name='safety_unanswered'),

    # 地震情報
    path('earthquake/', views.earthquake_list, name='earthquake_list'),
    path('earthquake/register/', views.earthquake_register, name='earthquake_register'),

    # 社員管理
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/detail/', views.employee_detail, name='employee_detail'),
    path('employees/add/', views.employee_add, name='employee_add'),
    path('employees/<int:employee_id>/edit/', views.employee_edit, name='employee_edit'),

    # 通知設定
    path('notifications/', views.notification_settings, name='notification_settings'),
    
    # ログイン画面
    path('login/', views.login_page, name='login'),
]
