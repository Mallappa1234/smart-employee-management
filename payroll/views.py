from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from accounts.decorators import role_required



from .models import Payroll
from employees.models import Employee

from django.contrib.auth.decorators import login_required
from accounts.models import EmployeeAccount
@login_required
def payslip(request, id):
    account = EmployeeAccount.objects.get(user=request.user)

    payroll = get_object_or_404(
        Payroll.objects.select_related('employee'),
        id=id,
        employee=account.employee
    )

    return render(request, 'payroll/payslip.html', {
        'payroll': payroll
    })


@login_required
def payroll_list(request):
    account = get_object_or_404(
        EmployeeAccount,
        user=request.user
    )

    if account.role == 'Employee':
        payrolls = Payroll.objects.filter(
            employee=account.employee
        ).select_related('employee').order_by('-year', '-month')
    elif account.role in ['Admin', 'HR']:
        payrolls = Payroll.objects.select_related(
            'employee'
        ).order_by('-year', '-month')
    else:
        raise PermissionDenied

    selected_payroll = None

    if request.method == 'POST':
        payroll_id = request.POST.get('payroll_id')

        selected_payroll = get_object_or_404(
            payrolls,
            id=payroll_id
        )

    return render(request, 'payroll/list.html', {
        'payrolls': payrolls,
        'selected_payroll': selected_payroll,
    })

@role_required('Admin', 'HR')
def add_payroll(request):
    employees = Employee.objects.filter(status='Active')

    if request.method == 'POST':
        try:
            employee = get_object_or_404(
                Employee,
                id=request.POST['employee']
            )

            month = int(request.POST['month'])
            year = int(request.POST['year'])
            basic = employee.salary
            allowances = float(request.POST['allowances'])
            deductions = float(request.POST['deductions'])

            if not 1 <= month <= 12 or year < 2000:
                raise ValueError("Invalid payroll month or year.")

            if allowances < 0 or deductions < 0:
                raise ValueError("Amounts cannot be negative.")

            net = float(basic) + allowances - deductions

            if net < 0:
                raise ValueError("Net salary cannot be negative.")

            Payroll.objects.create(
                employee=employee,
                month=month,
                year=year,
                basic_salary=basic,
                allowances=allowances,
                deductions=deductions,
                net_salary=net
            )

            messages.success(request, 'Payroll created successfully!')
            return redirect('payroll_list')

        except ValueError as error:
            messages.error(request, str(error))
        except Exception:
            messages.error(
                request,
                'Unable to create payroll. Check the details and duplicate records.'
            )

    return render(request, 'payroll/add.html', {
        'employees': employees,
        'current_month': timezone.localdate().month,
        'current_year': timezone.localdate().year
    })


