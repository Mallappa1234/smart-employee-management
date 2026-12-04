
from django.contrib import admin
from .models import EmployeeAccount


@admin.register(EmployeeAccount)
class EmployeeAccountAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee', 'role')
    list_filter = ('role',)
    search_fields = ('user__username', 'employee__employee_id')
