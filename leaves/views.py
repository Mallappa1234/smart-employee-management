
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models import Count, Q
from django.http import HttpResponse
from django.core.mail import send_mail
from datetime import date, timedelta
import csv

from .models import Leave, LeaveBalance
from employees.models import Employee
from accounts.models import EmployeeAccount
from accounts.decorators import role_required


@role_required('Admin', 'HR')
def leave_list(request):
    leaves = Leave.objects.select_related(
        'employee'
    ).order_by('-applied_on')

    return render(request, 'leaves/list.html', {
        'leaves': leaves
    })


# Approve or Reject Leave
@role_required('Admin', 'HR')
@require_POST
def update_leave(request, id, status):

    leave = get_object_or_404(Leave, id=id)

    if leave.status != 'Pending':
        messages.warning(
            request,
            'This leave application has already been processed.'
        )
        return redirect('leave_list')

    if status == 'Approved':

        balance = get_object_or_404(
            LeaveBalance,
            employee=leave.employee
        )

        leave_limits = {
            'Casual': balance.casual_leave,
            'Sick': balance.sick_leave,
            'Paid': balance.paid_leave,
            'Emergency': balance.emergency_leave,
        }

        if leave.leave_type not in leave_limits:
            messages.error(request, 'Invalid leave type.')
            return redirect('leave_list')

        approved_leaves = Leave.objects.filter(
            employee=leave.employee,
            leave_type=leave.leave_type,
            status='Approved'
        )

        used_days = sum(
            (item.end_date - item.start_date).days + 1
            for item in approved_leaves
        )

        requested_days = (
            leave.end_date - leave.start_date
        ).days + 1

        remaining_days = (
            leave_limits[leave.leave_type] - used_days
        )

        if requested_days > remaining_days:

            messages.error(
                request,
                f'Cannot approve leave! Only {remaining_days} '
                f'{leave.leave_type} leave days are available.'
            )

            return redirect('leave_list')

        leave.status = 'Approved'
        leave.save()
        send_mail(
    subject='Leave Application Approved',
    message=(
        f'Hello {leave.employee.first_name},\n\n'
        f'Your {leave.leave_type} leave application '
        f'from {leave.start_date} to {leave.end_date} '
        f'has been approved.\n\n'
        'Regards,\nHR Department'
    ),
    from_email=None,
    recipient_list=[leave.employee.email],
    fail_silently=False,
)

        messages.success(
            request,
            'Leave application approved successfully!'
        )

    elif status == 'Rejected':

        leave.status = 'Rejected'
        leave.save()
        send_mail(
    subject='Leave Application Rejected',
    message=(
        f'Hello {leave.employee.first_name},\n\n'
        f'Your {leave.leave_type} leave application '
        f'from {leave.start_date} to {leave.end_date} '
        'has been rejected.\n\n'
        'Regards,\nHR Department'
    ),
    from_email=None,
    recipient_list=[leave.employee.email],
    fail_silently=False,
)

        messages.success(
            request,
            'Leave application rejected successfully!'
        )

    else:
        messages.error(request, 'Invalid leave status.')

    return redirect('leave_list')


# Apply Leave
@role_required('Admin', 'HR', 'Employee')
def apply_leave(request):

    employees = Employee.objects.filter(status='Active')

    if request.method == 'POST':

        employee_id = request.POST['employee']
        leave_type = request.POST['leave_type']

        start_date = date.fromisoformat(
            request.POST['start_date']
        )

        end_date = date.fromisoformat(
            request.POST['end_date']
        )

        if start_date > end_date:
            messages.error(
                request,
                'End date must be after start date.'
            )
            return redirect('apply_leave')

        if start_date < date.today():
            messages.error(
                request,
                'You cannot apply for past dates.'
            )
            return redirect('apply_leave')

        # Check overlapping leave applications
        overlapping_leave = Leave.objects.filter(
            employee_id=employee_id,
            status__in=['Pending', 'Approved'],
            start_date__lte=end_date,
            end_date__gte=start_date
        ).exists()

        if overlapping_leave:
            messages.error(
                request,
                'You already have a pending or approved '
                'leave application for these dates!'
            )
            return redirect('apply_leave')

        employee = get_object_or_404(
            Employee,
            id=employee_id,
            status='Active'
        )

        balance = get_object_or_404(
            LeaveBalance,
            employee=employee
        )

        leave_days = (
            end_date - start_date
        ).days + 1

        approved_leaves = Leave.objects.filter(
            employee=employee,
            status='Approved',
            leave_type=leave_type
        )

        used_days = sum(
            (leave.end_date - leave.start_date).days + 1
            for leave in approved_leaves
        )

        leave_limits = {
            'Casual': balance.casual_leave,
            'Sick': balance.sick_leave,
            'Paid': balance.paid_leave,
            'Emergency': balance.emergency_leave,
        }

        if leave_type not in leave_limits:
            messages.error(
                request,
                'Invalid leave type.'
            )
            return redirect('apply_leave')

        remaining_days = (
            leave_limits[leave_type] - used_days
        )

        if leave_days > remaining_days:
            messages.error(
                request,
                f'Insufficient {leave_type} leave balance! '
                f'Available: {remaining_days} days.'
            )
            return redirect('apply_leave')

        Leave.objects.create(
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=request.POST['reason']
        )

        messages.success(
            request,
            'Leave application submitted!'
        )

        return redirect('leave_list')

    return render(request, 'leaves/apply.html', {
        'employees': employees
    })


# Employee Leave History
@login_required
def employee_leave_history(request):

    account = EmployeeAccount.objects.get(
        user=request.user
    )

    leaves = Leave.objects.filter(
        employee=account.employee
    ).order_by('-applied_on')

    return render(
        request,
        'leaves/employee_history.html',
        {'leaves': leaves}
    )


# Leave Analytics
@login_required
def leave_analytics(request):

    leaves = Leave.objects.select_related(
        'employee'
    ).order_by('-applied_on')

    employees = Employee.objects.all().order_by(
        'first_name'
    )

    selected_employee = request.GET.get('employee', '')

    if selected_employee:
        leaves = leaves.filter(
            employee_id=selected_employee
        )

    leave_stats = leaves.aggregate(
        pending=Count('id', filter=Q(status='Pending')),
        approved=Count('id', filter=Q(status='Approved')),
        rejected=Count('id', filter=Q(status='Rejected'))
    )

    selected_status = request.GET.get('status', '')

    if selected_status:
        leaves = leaves.filter(
            status=selected_status
        )

    total_leaves = leaves.count()

    employee_leave_data = (
        leaves.values(
            'employee__employee_id',
            'employee__first_name',
            'employee__last_name'
        )
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    context = {
        'leaves': leaves,
        'total_leaves': total_leaves,
        'pending_count': leave_stats['pending'],
        'approved_count': leave_stats['approved'],
        'rejected_count': leave_stats['rejected'],
        'employee_leave_data': employee_leave_data,
        'employees': employees,
        'selected_employee': selected_employee,
        'selected_status': selected_status,
    }

    return render(
        request,
        'leaves/analytics.html',
        context
    )


# Export Leave CSV
@login_required
def export_leave_csv(request):

    leaves = Leave.objects.select_related(
        'employee'
    ).order_by('-applied_on')

    selected_employee = request.GET.get('employee', '')

    if selected_employee:
        leaves = leaves.filter(
            employee_id=selected_employee
        )

    selected_status = request.GET.get('status', '')

    if selected_status:
        leaves = leaves.filter(
            status=selected_status
        )

    response = HttpResponse(
        content_type='text/csv'
    )

    response['Content-Disposition'] = (
        'attachment; filename="leave_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Employee ID',
        'Employee Name',
        'Leave Type',
        'Start Date',
        'End Date',
        'Reason',
        'Status',
        'Applied On'
    ])

    for leave in leaves:
        writer.writerow([
            leave.employee.employee_id,
            f"{leave.employee.first_name} "
            f"{leave.employee.last_name}",
            leave.leave_type,
            leave.start_date,
            leave.end_date,
            leave.reason,
            leave.status,
            leave.applied_on
        ])

    return response


# Leave Calendar
@login_required
def leave_calendar(request):

    leaves = Leave.objects.select_related(
        'employee'
    ).order_by('start_date')

    events = []

    for leave in leaves:

        if leave.status == 'Approved':
            color = '#198754'

        elif leave.status == 'Pending':
            color = '#ffc107'

        else:
            color = '#dc3545'

        events.append({
            'title': (
                f"{leave.employee.first_name} "
                f"{leave.employee.last_name} - "
                f"{leave.leave_type}"
            ),
            'start': leave.start_date.isoformat(),
            'end': (
                leave.end_date + timedelta(days=1)
            ).isoformat(),
            'backgroundColor': color,
            'borderColor': color,
        })

    return render(
        request,
        'leaves/calendar.html',
        {'events': events}
    )


# Leave Balance List
@login_required
def leave_balance_list(request):

    balances = LeaveBalance.objects.select_related(
        'employee'
    ).order_by('employee__first_name')

    for balance in balances:

        approved_leaves = Leave.objects.filter(
            employee=balance.employee,
            status='Approved'
        )

        casual_used = 0
        sick_used = 0
        paid_used = 0
        emergency_used = 0

        for leave in approved_leaves:

            days = (
                leave.end_date - leave.start_date
            ).days + 1

            if leave.leave_type == 'Casual':
                casual_used += days

            elif leave.leave_type == 'Sick':
                sick_used += days

            elif leave.leave_type == 'Paid':
                paid_used += days

            elif leave.leave_type == 'Emergency':
                emergency_used += days

        balance.casual_used = casual_used
        balance.casual_remaining = (
            balance.casual_leave - casual_used
        )

        balance.sick_used = sick_used
        balance.sick_remaining = (
            balance.sick_leave - sick_used
        )

        balance.paid_used = paid_used
        balance.paid_remaining = (
            balance.paid_leave - paid_used
        )

        balance.emergency_used = emergency_used
        balance.emergency_remaining = (
            balance.emergency_leave - emergency_used
        )

    context = {
        'balances': balances,
    }

    return render(
        request,
        'leaves/balance_list.html',
        context
    )


# Edit Leave Balance
@login_required
@role_required('Admin', 'HR')
def edit_leave_balance(request, pk):

    balance = get_object_or_404(
        LeaveBalance,
        pk=pk
    )

    if request.method == 'POST':

        balance.casual_leave = request.POST.get(
            'casual_leave'
        )

        balance.sick_leave = request.POST.get(
            'sick_leave'
        )

        balance.paid_leave = request.POST.get(
            'paid_leave'
        )

        balance.emergency_leave = request.POST.get(
            'emergency_leave'
        )

        balance.save()

        messages.success(
            request,
            'Leave balance updated successfully!'
        )

        return redirect('leave_balance_list')

    return render(
        request,
        'leaves/edit_balance.html',
        {'balance': balance}
    )
