from django.urls import path
from . import views

urlpatterns = [
    path('', views.attendance_list, name='attendance_list'),
    path('mark/', views.mark_attendance, name='mark_attendance'),
    path('check-in/', views.employee_check_in, name='employee_check_in'),
path('check-out/', views.employee_check_out, name='employee_check_out'),
path('report/', views.attendance_report, name='attendance_report'),
path('export/', views.export_attendance_csv, name='export_attendance_csv'),
]
