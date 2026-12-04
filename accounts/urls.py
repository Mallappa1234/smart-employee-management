
from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.employee_login, name='employee_login'),
    path('logout/', views.employee_logout, name='employee_logout'),

path('dashboard/', views.employee_dashboard, name='employee_dashboard'),
path('profile/', views.employee_profile, name='employee_profile'),
path('home/', views.role_home, name='role_home'),

]
