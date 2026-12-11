
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count
from .models import EmployeeAccount
from attendance.models import Attendance
from leaves.models import Leave
from payroll.models import Payroll
from .decorators import role_required
from django.db import connection
from django.contrib.auth.models import User


def employee_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        print("LOGIN DATABASE:", connection.vendor)
        print("LOGIN USER EXISTS:", User.objects.filter(username=username).exists())
        print("LOGIN AUTHENTICATION:", user is not None)

        if user is not None:
            if hasattr(user, 'employeeaccount'):
                login(request, user)
                return redirect('role_home')
            else:
                messages.error(request, 'Employee account not found.')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')

def employee_logout(request):
    logout(request)
    return redirect('employee_login')


def employee_dashboard(request):
    try:
        account = EmployeeAccount.objects.select_related(
            'employee',
            'employee__department'
        ).get(user=request.user)
    except EmployeeAccount.DoesNotExist:
        messages.error(
            request,
            'No employee profile is linked to this account. Ask an administrator to link it.'
        )
        return redirect('employee_login')

    employee = account.employee

    today_attendance = Attendance.objects.filter(
        employee=employee,
        date=timezone.localdate()
    ).first()

    attendance_records = Attendance.objects.filter(
        employee=employee
    ).order_by('-date')[:5]

    leave_records = Leave.objects.filter(
        employee=employee
    ).order_by('-applied_on')[:5]

    payroll_records = Payroll.objects.filter(
        employee=employee
    ).order_by('-year', '-month')[:5]

    attendance_summary = Attendance.objects.filter(
        employee=employee,
        date__month=timezone.localdate().month,
        date__year=timezone.localdate().year
    ).values('status').annotate(total=Count('id'))

    attendance_counts = {
        'Present': 0,
        'Absent': 0,
        'Half Day': 0
    }

    for item in attendance_summary:
        attendance_counts[item['status']] = item['total']

    attendance_counts['Half_Day'] = attendance_counts.pop('Half Day')

    context = {
        'employee': employee,
        'attendance_records': attendance_records,
        'leave_records': leave_records,
        'payroll_records': payroll_records,
        'today_attendance': today_attendance,
        'attendance_counts': attendance_counts,
    }

    return render(request, 'accounts/dashboard.html', context)

@login_required
def employee_profile(request):
        account = EmployeeAccount.objects.select_related(
            'employee',
            'employee__department'
        ).get(user=request.user)

        return render(
            request,
            'accounts/profile.html',
            {'employee': account.employee}
        )
@login_required
def role_home(request):
    try:
        account = EmployeeAccount.objects.get(user=request.user)
    except EmployeeAccount.DoesNotExist:
        return redirect('employee_login')

    if account.role in ['Admin', 'HR']:
        return redirect('dashboard')

    if account.role == 'Employee':
        return redirect('employee_dashboard')

    return redirect('employee_login')