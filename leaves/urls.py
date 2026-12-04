from django.urls import path
from . import views

urlpatterns = [
    path('', views.leave_list, name='leave_list'),
    path('apply/', views.apply_leave, name='apply_leave'),
    path(
        'update/<int:id>/<str:status>/',
        views.update_leave,
        name='update_leave'
    ),
    path(
        'my-history/',
        views.employee_leave_history,
        name='employee_leave_history'
    ),
    path('analytics/', views.leave_analytics, name='leave_analytics'),
    path('export/', views.export_leave_csv, name='export_leave_csv'),
    path('calendar/', views.leave_calendar, name='leave_calendar'),
    path('balance/', views.leave_balance_list, name='leave_balance_list'),
    path(
        'balance/<int:pk>/edit/',
        views.edit_leave_balance,
        name='edit_leave_balance'
    ),
]
