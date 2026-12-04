
import csv

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone

from accounts.models import EmployeeAccount
from accounts.decorators import role_required
from employees.models import Employee
from .models import Attendance


@role_required('Admin', 'HR', 'Employee')
def attendance_list(request):
    account = EmployeeAccount.objects.get(user=request.user)

    records = Attendance.objects.select_related(
        'employee'
    ).order_by('-date')

    # Employees can view only their own attendance
    if account.role == 'Employee':
        records = records.filter(
            employee=account.employee
        )

    return render(request, 'attendance/list.html', {
        'records': records
    })


@role_required('Admin', 'HR')
def mark_attendance(request):
    employees = Employee.objects.filter(
        status='Active'
    )

    if request.method == 'POST':
        employee_id = request.POST.get('employee')
        status = request.POST.get('status')

        Attendance.objects.update_or_create(
            employee_id=employee_id,
            date=timezone.localdate(),
            defaults={'status': status}
        )

        return redirect('attendance_list')

    return render(request, 'attendance/marks.html', {
        'employees': employees
    })


@login_required
def employee_check_in(request):
    account = EmployeeAccount.objects.get(
        user=request.user
    )

    employee = account.employee
    today = timezone.localdate()

    attendance, created = Attendance.objects.get_or_create(
        employee=employee,
        date=today,
        defaults={'status': 'Present'}
    )

    if attendance.check_in is None:
        attendance.check_in = timezone.localtime().time()
        attendance.status = 'Present'
        attendance.save()

    return redirect('employee_dashboard')


@login_required
def employee_check_out(request):
    account = EmployeeAccount.objects.get(
        user=request.user
    )

    employee = account.employee
    today = timezone.localdate()

    attendance = Attendance.objects.filter(
        employee=employee,
        date=today
    ).first()

    if attendance and attendance.check_in and not attendance.check_out:
        attendance.check_out = timezone.localtime().time()
        attendance.save()

    return redirect('employee_dashboard')


@role_required('Admin', 'HR')
def attendance_report(request):

    records = Attendance.objects.select_related(
        'employee'
    ).order_by('-date')

    employees = Employee.objects.all().order_by(
        'first_name'
    )

    # Employee filter
    selected_employee = request.GET.get('employee', '')

    if selected_employee:
        records = records.filter(
            employee_id=selected_employee
        )

    # Date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        records = records.filter(
            date__gte=start_date
        )

    if end_date:
        records = records.filter(
            date__lte=end_date
        )

    # Attendance statistics
    attendance_stats = records.aggregate(
        present=Count(
            'id',
            filter=Q(status='Present')
        ),
        absent=Count(
            'id',
            filter=Q(status='Absent')
        ),
        half_day=Count(
            'id',
            filter=Q(status='Half Day')
        )
    )

    total_records = (
        attendance_stats['present']
        + attendance_stats['absent']
        + attendance_stats['half_day']
    )

    attendance_percentage = (
        round(
            attendance_stats['present'] / total_records * 100,
            2
        )
        if total_records > 0 else 0
    )

    context = {
        'records': records,
        'employees': employees,
        'selected_employee': selected_employee,
        'start_date': start_date,
        'end_date': end_date,
        'present_count': attendance_stats['present'],
        'absent_count': attendance_stats['absent'],
        'half_day_count': attendance_stats['half_day'],
        'total_records': total_records,
        'attendance_percentage': attendance_percentage,
    }

    return render(
        request,
        'attendance/report.html',
        context
    )


@role_required('Admin', 'HR')
def export_attendance_csv(request):

    records = Attendance.objects.select_related(
        'employee'
    ).order_by('-date')

    # Employee filter
    selected_employee = request.GET.get('employee', '')

    if selected_employee:
        records = records.filter(
            employee_id=selected_employee
        )

    # Date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        records = records.filter(
            date__gte=start_date
        )

    if end_date:
        records = records.filter(
            date__lte=end_date
        )

    response = HttpResponse(
        content_type='text/csv'
    )

    response['Content-Disposition'] = (
        'attachment; filename="attendance_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Employee ID',
        'Employee Name',
        'Department',
        'Date',
        'Check In',
        'Check Out',
        'Status'
    ])

    for record in records:
        writer.writerow([
            record.employee.employee_id,
            f"{record.employee.first_name} {record.employee.last_name}",
            record.employee.department,
            record.date,
            record.check_in or '-',
            record.check_out or '-',
            record.status
        ])

    return response
