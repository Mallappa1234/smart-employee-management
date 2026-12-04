from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import get_object_or_404
from .models import Employee
from departments.models import Department
from django.db.models import Count, Sum
from accounts.decorators import role_required
from django.db import models
from django.db.models import ProtectedError
from payroll.models import Payroll
from django.db import models
from django.shortcuts import render
from django.core.paginator import Paginator
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO
from reportlab.lib.utils import ImageReader
import os
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import timedelta
from attendance.models import Attendance
from leaves.models import Leave
from calendar import month_abbr
from django.utils.dateparse import parse_date
import qrcode
import base64
from io import BytesIO
from django.urls import reverse
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from django.http import HttpResponse
from .forms import EmployeeDocumentForm
from .models import Employee, EmployeeDocument
from django.http import FileResponse
from django.utils import timezone
from datetime import timedelta
from .models import Employee, EmployeeDocument
from django.contrib import messages
from django.views.decorators.http import require_POST
from .forms import RenewalDocumentForm
from django.db import transaction
import mimetypes
from django.db.models import Q
from datetime import timedelta
from django.core.paginator import Paginator
import zipfile
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import redirect
from io import BytesIO
from django.http import HttpResponse
from .models import DocumentAccessLog
import openpyxl
from django.http import HttpResponse
from django.db.models import Count
from django.db.models.functions import TruncDate
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


@role_required('Admin', 'HR')


@role_required('Admin', 'HR')
def employee_list(request):

    employees = Employee.objects.all().order_by(
        models.Case(
            models.When(status='Active', then=0),
            models.When(status='Inactive', then=1),
            output_field=models.IntegerField()
        ),
        '-id'
    )

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        employees = employees.filter(
            models.Q(first_name__icontains=search) |
            models.Q(last_name__icontains=search) |
            models.Q(employee_id__icontains=search) |
            models.Q(email__icontains=search)
        )

    # Department filter
    department_id = request.GET.get('department', '')

    if department_id:
        employees = employees.filter(
            department_id=department_id
        )

    # Designation filter
    designation = request.GET.get('designation', '').strip()

    if designation:
        employees = employees.filter(
            designation__icontains=designation
        )

    # Status filter
    status = request.GET.get('status', '')

    if status in ['Active', 'Inactive']:
        employees = employees.filter(status=status)

    # Joining date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        employees = employees.filter(
            joining_date__gte=start_date
        )

    if end_date:
        employees = employees.filter(
            joining_date__lte=end_date
        )

    # Salary filters
    min_salary = request.GET.get('min_salary', '')
    max_salary = request.GET.get('max_salary', '')

    if min_salary:
        employees = employees.filter(
            salary__gte=min_salary
        )

    if max_salary:
        employees = employees.filter(
            salary__lte=max_salary
        )

    # Pagination
    paginator = Paginator(employees, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # Departments for dropdown
    departments = Department.objects.all().order_by('name')

    return render(request, 'employees/employee_list.html', {
        'employees': page_obj,
        'page_obj': page_obj,
        'search': search,
        'departments': departments,
        'selected_department': department_id,
        'designation': designation,
        'selected_status': status,
        'start_date': start_date,
        'end_date': end_date,
        'min_salary': min_salary,
        'max_salary': max_salary,
    })

@role_required('Admin', 'HR')
def add_employee(request):
    departments = Department.objects.all()

    if request.method == 'POST':
        employee_id = request.POST['employee_id'].strip()
        email = request.POST['email'].strip()

        if Employee.objects.filter(employee_id=employee_id).exists():
            messages.error(request, 'This Employee ID already exists.')

        elif Employee.objects.filter(email__iexact=email).exists():
            messages.error(request, 'This email already exists.')

        else:
            Employee.objects.create(
                employee_id=employee_id,
                first_name=request.POST['first_name'],
                last_name=request.POST['last_name'],
                email=email,
                phone=request.POST['phone'],
                designation=request.POST['designation'],
                department_id=request.POST['department'],
                joining_date=request.POST['joining_date'],
                salary=request.POST['salary'],
                status=request.POST['status'],
                profile_photo=request.FILES.get('profile_photo'),
            )

            messages.success(request, 'Employee added successfully!')
            return redirect('employee_list')

    return render(request, 'employees/add_employee.html', {
        'departments': departments,
        'employee': None
    })

@role_required('Admin', 'HR')
def edit_employee(request, id):
    employee = get_object_or_404(Employee, id=id)
    departments = Department.objects.all()

    if request.method == 'POST':
        employee.employee_id = request.POST['employee_id']
        employee.first_name = request.POST['first_name']
        employee.last_name = request.POST['last_name']
        employee.email = request.POST['email']
        employee.phone = request.POST['phone']
        employee.designation = request.POST['designation']
        employee.department_id = request.POST['department']
        employee.joining_date = request.POST['joining_date']
        employee.salary = request.POST['salary']
        employee.status = request.POST['status']

        if request.FILES.get('profile_photo'):
            employee.profile_photo = request.FILES['profile_photo']

        employee.save()

        messages.success(request, 'Employee updated successfully!')
        return redirect('employee_list')

    return render(request, 'employees/add_employee.html', {
        'departments': departments,
        'employee': employee
    })

from accounts.models import EmployeeAccount
from django.core.exceptions import PermissionDenied


@role_required('Admin', 'HR', 'Employee')
def employee_profile(request, id):

    employee = get_object_or_404(
        Employee.objects.select_related('department'),
        id=id
    )

    account = EmployeeAccount.objects.get(user=request.user)

    # Employees can view only their own profile
    if account.role == 'Employee':
        if account.employee_id != employee.id:
            raise PermissionDenied

    today = timezone.localdate()
    joining_date = employee.joining_date

    if joining_date <= today:
        duration = relativedelta(today, joining_date)

        joining_duration = (
            f"{duration.years} Years, "
            f"{duration.months} Months, "
            f"{duration.days} Days"
        )
    else:
        joining_duration = "Joining date is in the future"

    return render(
        request,
        'employees/employee_profile.html',
        {
            'employee': employee,
            'joining_duration': joining_duration
        }
    )


@role_required('Admin', 'HR')
@require_POST
def delete_employee(request, id):
    employee = get_object_or_404(Employee, id=id)

    if Payroll.objects.filter(employee=employee).exists():
        employee.status = 'Inactive'
        employee.save()

        messages.warning(
            request,
            'Employee has payroll records. Employee marked as Inactive instead.'
        )
        return redirect('employee_list')

    employee.delete()
    messages.success(request, 'Employee deleted successfully!')
    return redirect('employee_list')


@role_required('Admin', 'HR')
@require_POST
def bulk_delete_employees(request):

    from django.db.models.deletion import ProtectedError

    employee_ids = request.POST.getlist('employee_ids')

    if not employee_ids:
        messages.warning(request, 'Please select at least one employee.')
        return redirect('employee_list')

    deleted_count = 0
    inactive_count = 0

    employees = Employee.objects.filter(id__in=employee_ids)

    for employee in employees:

        if Payroll.objects.filter(employee=employee).exists():
            employee.status = 'Inactive'
            employee.save()
            inactive_count += 1

        else:
            try:
                employee.delete()
                deleted_count += 1

            except ProtectedError:
                employee.status = 'Inactive'
                employee.save()
                inactive_count += 1

    if deleted_count:
        messages.success(
            request,
            f'{deleted_count} employees deleted successfully.'
        )

    if inactive_count:
        messages.warning(
            request,
            f'{inactive_count} employees had protected records and were marked Inactive.'
        )

    return redirect('employee_list')


@role_required('Admin', 'HR')
def dashboard(request):

    # Dashboard Date Filters
    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if start_date and end_date and start_date > end_date:
        messages.error(request, 'Start date cannot be after end date.')
        start_date = None
        end_date = None

    # Employee Statistics with Date Filter
    employee_stats = Employee.objects.all()

    if start_date:
        employee_stats = employee_stats.filter(
            joining_date__gte=start_date
        )

    if end_date:
        employee_stats = employee_stats.filter(
            joining_date__lte=end_date
        )

    total_employees = employee_stats.count()

    active_employees = employee_stats.filter(
        status='Active'
    ).count()

    inactive_employees = employee_stats.filter(
        status='Inactive'
    ).count()

    total_departments = Department.objects.count()

    total_salary = employee_stats.aggregate(
        total=Sum('salary')
    )['total'] or 0

    # Department-wise Employee Count with Date Filter
    department_employee_filter = models.Q()

    if start_date:
        department_employee_filter &= models.Q(
            employee__joining_date__gte=start_date
        )

    if end_date:
        department_employee_filter &= models.Q(
            employee__joining_date__lte=end_date
        )

    department_data = Department.objects.annotate(
        employee_count=Count(
            'employee',
            filter=department_employee_filter
        )
    ).order_by('name')

    # Department-wise Active vs Inactive Employees
    department_status_data = Department.objects.annotate(
        active_count=Count(
            'employee',
            filter=department_employee_filter & models.Q(
                employee__status='Active'
            )
        ),
        inactive_count=Count(
            'employee',
            filter=department_employee_filter & models.Q(
                employee__status='Inactive'
            )
        )
    ).order_by('name')

    department_status_labels = [
        item.name for item in department_status_data
    ]

    department_active_counts = [
        item.active_count for item in department_status_data
    ]

    department_inactive_counts = [
        item.inactive_count for item in department_status_data
    ]

    # Recent Employees
    recent_employees = Employee.objects.select_related(
        'department'
    ).order_by('-joining_date')[:5]

    # Monthly Joining Statistics
    six_months_ago = timezone.localdate() - timedelta(days=180)

    employee_filter = Employee.objects.all()

    if start_date:
        employee_filter = employee_filter.filter(
            joining_date__gte=start_date
        )
    else:
        employee_filter = employee_filter.filter(
            joining_date__gte=six_months_ago
        )

    if end_date:
        employee_filter = employee_filter.filter(
            joining_date__lte=end_date
        )

    monthly_joinings = (
        employee_filter
        .annotate(month=TruncMonth('joining_date'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    joining_labels = [
        item['month'].strftime('%b %Y')
        for item in monthly_joinings
    ]

    joining_counts = [
        item['total']
        for item in monthly_joinings
    ]

    # Attendance Analytics - Today
    today = timezone.localdate()

    present_today = Attendance.objects.filter(
        date=today,
        status='Present'
    ).count()

    absent_today = Attendance.objects.filter(
        date=today,
        status='Absent'
    ).count()

    half_day_today = Attendance.objects.filter(
        date=today,
        status='Half Day'
    ).count()

    total_marked_today = (
        present_today + absent_today + half_day_today
    )

    attendance_percentage = (
        round((present_today / total_marked_today) * 100, 2)
        if total_marked_today > 0 else 0
    )

    # Monthly Attendance Statistics
    attendance_filter = Attendance.objects.filter(
        date__lte=today
    )

    if start_date:
        attendance_filter = attendance_filter.filter(
            date__gte=start_date
        )
    else:
        attendance_filter = attendance_filter.filter(
            date__gte=six_months_ago
        )

    if end_date:
        attendance_filter = attendance_filter.filter(
            date__lte=end_date
        )

    monthly_attendance = (
        attendance_filter
        .annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(
            present=Count(
                'id',
                filter=models.Q(status='Present')
            ),
            absent=Count(
                'id',
                filter=models.Q(status='Absent')
            ),
            half_day=Count(
                'id',
                filter=models.Q(status='Half Day')
            )
        )
        .order_by('month')
    )

    attendance_labels = [
        item['month'].strftime('%b %Y')
        for item in monthly_attendance
    ]

    attendance_present = [
        item['present']
        for item in monthly_attendance
    ]

    attendance_absent = [
        item['absent']
        for item in monthly_attendance
    ]

    attendance_half_day = [
        item['half_day']
        for item in monthly_attendance
    ]

    # Monthly Payroll Analytics
    payroll_labels = []
    payroll_totals = []

    current_month = timezone.localdate().replace(day=1)

    for offset in range(5, -1, -1):

        target_month = current_month - relativedelta(
            months=offset
        )

        payroll_filter = Payroll.objects.filter(
            month=target_month.month,
            year=target_month.year
        )

        if start_date:
            payroll_filter = payroll_filter.filter(
                year__gte=start_date.year
            )

        if end_date:
            payroll_filter = payroll_filter.filter(
                year__lte=end_date.year
            )

        if start_date and target_month < start_date.replace(day=1):
            total = 0

        elif end_date and target_month > end_date.replace(day=1):
            total = 0

        else:
            total = payroll_filter.aggregate(
                total=Sum('net_salary')
            )['total'] or 0

        payroll_labels.append(
            target_month.strftime('%b %Y')
        )

        payroll_totals.append(float(total))

    # Leave Status Analytics
    leave_filter = Leave.objects.all()

    if start_date:
        leave_filter = leave_filter.filter(
            start_date__gte=start_date
        )

    if end_date:
        leave_filter = leave_filter.filter(
            start_date__lte=end_date
        )

    pending_leaves = leave_filter.filter(
        status='Pending'
    ).count()

    approved_leaves = leave_filter.filter(
        status='Approved'
    ).count()

    rejected_leaves = leave_filter.filter(
        status='Rejected'
    ).count()

    leave_labels = [
        'Pending',
        'Approved',
        'Rejected'
    ]

    leave_counts = [
        pending_leaves,
        approved_leaves,
        rejected_leaves
    ]

       # Employee Document Expiry Analytics
    today_plus_30 = today + timedelta(days=30)

    # Total current documents
    total_documents = EmployeeDocument.objects.filter(
        is_current=True
    ).count()

    # Expired current documents
    expired_documents = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__lt=today
    ).count()

    # Documents expiring within 30 days
    expiring_soon_documents = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__gte=today,
        expiry_date__lte=today_plus_30
    ).count()

    # Valid current documents
    valid_documents = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__gt=today_plus_30
    ).count()

    # Documents without expiry dates
    no_expiry_documents = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__isnull=True
    ).count()

    # Document Expiry Reminder Notifications

    expired_document_alerts = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__lt=today
    ).select_related(
        'employee'
    ).order_by('expiry_date')[:10]

    expiring_soon_alerts = EmployeeDocument.objects.filter(
        is_current=True,
        expiry_date__gte=today,
        expiry_date__lte=today_plus_30
    ).select_related(
        'employee'
    ).order_by('expiry_date')[:10]

    # Dashboard Context
    context = {
        'start_date': start_date,
        'end_date': end_date,

        # Employee Statistics
        'total_employees': total_employees,
        'active_employees': active_employees,
        'inactive_employees': inactive_employees,
        'total_departments': total_departments,
        'total_salary': total_salary,

        # Employee Data
        'department_data': department_data,
        'recent_employees': recent_employees,

        # Joining Analytics
        'joining_labels': joining_labels,
        'joining_counts': joining_counts,

        # Leave Analytics
        'leave_labels': leave_labels,
        'leave_counts': leave_counts,

        # Payroll Analytics
        'payroll_labels': payroll_labels,
        'payroll_totals': payroll_totals,

        # Today's Attendance
        'present_today': present_today,
        'absent_today': absent_today,
        'half_day_today': half_day_today,
        'attendance_percentage': attendance_percentage,

        # Attendance Analytics
        'attendance_labels': attendance_labels,
        'attendance_present': attendance_present,
        'attendance_absent': attendance_absent,
        'attendance_half_day': attendance_half_day,

        'department_status_labels': department_status_labels,
        'department_active_counts': department_active_counts,
        'department_inactive_counts': department_inactive_counts,

        # Document Expiry Statistics
        'total_documents': total_documents,
        'expired_documents': expired_documents,
        'expiring_soon_documents': expiring_soon_documents,
        'valid_documents': valid_documents,
        'no_expiry_documents': no_expiry_documents,
        'expired_document_alerts': expired_document_alerts,
        'expiring_soon_alerts': expiring_soon_alerts,
    }

    return render(request, 'dashboard.html', context)

@role_required('Admin', 'HR')
def download_employee_pdf(request, id):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    from io import BytesIO
    from django.utils import timezone
    from dateutil.relativedelta import relativedelta

    employee = get_object_or_404(
        Employee.objects.select_related('department'),
        id=id
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    # Background
    pdf.setFillColor(colors.HexColor("#f4f6f9"))
    pdf.rect(0, 0, width, height, fill=1, stroke=0)

    # Header
    pdf.setFillColor(colors.HexColor("#17365D"))
    pdf.rect(0, height - 110, width, 110, fill=1, stroke=0)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(50, height - 55, "EMPLOYEE PROFILE")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, height - 80, "Employee Management System")

    # Main card
    pdf.setFillColor(colors.white)
    pdf.roundRect(35, 65, width - 70, height - 205, 12, fill=1, stroke=0)

    # Employee photo
    if employee.profile_photo:
        try:
            photo_path = employee.profile_photo.path
            if os.path.exists(photo_path):
                pdf.drawImage(
                    ImageReader(photo_path),
                    width - 155,
                    height - 225,
                    width=90,
                    height=90,
                    preserveAspectRatio=True,
                    mask='auto'
                )
        except (OSError, ValueError):
            pass

    # Employee name
    pdf.setFillColor(colors.HexColor("#17365D"))
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(
        55,
        height - 150,
        f"{employee.first_name} {employee.last_name}"
    )

    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(colors.grey)
    pdf.drawString(55, height - 170, employee.designation)

    # Section heading
    pdf.setFillColor(colors.HexColor("#17365D"))
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(55, height - 230, "PERSONAL INFORMATION")

    pdf.setStrokeColor(colors.lightgrey)
    pdf.line(55, height - 240, width - 55, height - 240)

    details = [
        ("Employee ID", employee.employee_id),
        ("First Name", employee.first_name),
        ("Last Name", employee.last_name),
        ("Email", employee.email),
        ("Phone", employee.phone),
        ("Department", str(employee.department)),
        ("Designation", employee.designation),
        ("Joining Date", str(employee.joining_date)),
        ("Monthly Salary", f"Rs. {employee.salary}"),
        ("Status", employee.status),
    ]

    y = height - 270

    for label, value in details:
        pdf.setFont("Helvetica-Bold", 10)
        pdf.setFillColor(colors.HexColor("#444444"))
        pdf.drawString(55, y, label)

        pdf.setFont("Helvetica", 10)
        pdf.setFillColor(colors.HexColor("#222222"))
        pdf.drawString(190, y, str(value))

        y -= 25

    # Company experience
    today = timezone.localdate()

    if employee.joining_date <= today:
        duration = relativedelta(today, employee.joining_date)
        experience = (
            f"{duration.years} Years, "
            f"{duration.months} Months, "
            f"{duration.days} Days"
        )
    else:
        experience = "Joining date is in the future"

    pdf.setFillColor(colors.HexColor("#17365D"))
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(55, y - 5, "COMPANY EXPERIENCE")

    pdf.setFillColor(colors.HexColor("#198754"))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(55, y - 25, experience)

    # Footer
    pdf.setFillColor(colors.grey)
    pdf.setFont("Helvetica", 8)
    pdf.drawCentredString(
        width / 2,
        85,
        "Generated by Employee Management System"
    )

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="Employee_{employee.employee_id}.pdf"'
    )

    return response



@role_required('Admin', 'HR')
def download_dashboard_pdf(request):

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    # Date Filters
    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if start_date and end_date and start_date > end_date:
        messages.error(request, 'Invalid date range.')
        return redirect('dashboard')

    # Employee Statistics
    employee_filter = Employee.objects.all()

    if start_date:
        employee_filter = employee_filter.filter(
            joining_date__gte=start_date
        )

    if end_date:
        employee_filter = employee_filter.filter(
            joining_date__lte=end_date
        )

    total_employees = employee_filter.count()

    active_employees = employee_filter.filter(
        status='Active'
    ).count()

    inactive_employees = employee_filter.filter(
        status='Inactive'
    ).count()

    total_salary = employee_filter.aggregate(
        total=Sum('salary')
    )['total'] or 0

    total_departments = Department.objects.count()

    # Department Statistics
    department_employee_filter = models.Q()

    if start_date:
        department_employee_filter &= models.Q(
            employee__joining_date__gte=start_date
        )

    if end_date:
        department_employee_filter &= models.Q(
            employee__joining_date__lte=end_date
        )

    department_data = Department.objects.annotate(
        active_count=Count(
            'employee',
            filter=department_employee_filter & models.Q(
                employee__status='Active'
            )
        ),
        inactive_count=Count(
            'employee',
            filter=department_employee_filter & models.Q(
                employee__status='Inactive'
            )
        )
    ).order_by('name')

    # Today's Attendance
    today = timezone.localdate()

    present_today = Attendance.objects.filter(
        date=today,
        status='Present'
    ).count()

    absent_today = Attendance.objects.filter(
        date=today,
        status='Absent'
    ).count()

    # Create PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="Dashboard_Report.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph(
            "EMPLOYEE MANAGEMENT DASHBOARD REPORT",
            styles['Title']
        )
    )

    elements.append(Spacer(1, 15))

    # Report Date Range
    if start_date or end_date:
        date_range = (
            f"Date Range: {start_date or 'Beginning'} "
            f"to {end_date or 'Today'}"
        )
    else:
        date_range = "Date Range: All Records"

    elements.append(
        Paragraph(date_range, styles['Normal'])
    )

    elements.append(Spacer(1, 20))

    # Employee Summary
    elements.append(
        Paragraph("Employee Statistics", styles['Heading2'])
    )

    summary_data = [
        ['Metric', 'Value'],
        ['Total Employees', str(total_employees)],
        ['Active Employees', str(active_employees)],
        ['Inactive Employees', str(inactive_employees)],
        ['Total Departments', str(total_departments)],
        ['Total Monthly Salary', f"Rs. {total_salary}"],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[3 * inch, 2 * inch]
    )

    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#17365D')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
    ]))

    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # Department Summary
    elements.append(
        Paragraph("Department-wise Employee Statistics", styles['Heading2'])
    )

    department_table_data = [
        ['Department', 'Active', 'Inactive', 'Total']
    ]

    for department in department_data:
        department_table_data.append([
            department.name,
            str(department.active_count),
            str(department.inactive_count),
            str(
                department.active_count +
                department.inactive_count
            )
        ])

    department_table = Table(
        department_table_data,
        colWidths=[2.5 * inch, 1 * inch, 1 * inch, 1 * inch]
    )

    department_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#17365D')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
    ]))

    elements.append(department_table)
    elements.append(Spacer(1, 20))

    # Attendance Summary
    elements.append(
        Paragraph("Today's Attendance", styles['Heading2'])
    )

    attendance_data = [
        ['Attendance Status', 'Count'],
        ['Present', str(present_today)],
        ['Absent', str(absent_today)],
    ]

    attendance_table = Table(
        attendance_data,
        colWidths=[3 * inch, 2 * inch]
    )

    attendance_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#17365D')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(attendance_table)

    document.build(elements)

    return response

@role_required('Admin', 'HR')
def download_dashboard_excel(request):

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from django.http import HttpResponse
    from django.db.models import Count, Q, Sum
    from employees.models import Employee
    from departments.models import Department

    # Date filters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    employee_filter = Q()

    if start_date:
        employee_filter &= Q(joining_date__gte=start_date)

    if end_date:
        employee_filter &= Q(joining_date__lte=end_date)

    # Employee statistics
    employees = Employee.objects.filter(employee_filter)

    total_employees = employees.count()
    active_employees = employees.filter(status='Active').count()
    inactive_employees = employees.filter(status='Inactive').count()

    total_salary = employees.aggregate(
        total=Sum('salary')
    )['total'] or 0

    # Create workbook
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Dashboard Report"

    # Title
    sheet.merge_cells('A1:B1')
    sheet['A1'] = "SMART EMPLOYEE MANAGEMENT SYSTEM"
    sheet['A1'].font = Font(bold=True, size=16, color="FFFFFF")
    sheet['A1'].fill = PatternFill(
        start_color="1F4E78",
        end_color="1F4E78",
        fill_type="solid"
    )
    sheet['A1'].alignment = Alignment(horizontal="center")

    # Employee statistics
    sheet.append([])
    sheet.append(["Employee Statistics", "Value"])

    statistics = [
        ["Total Employees", total_employees],
        ["Active Employees", active_employees],
        ["Inactive Employees", inactive_employees],
        ["Total Salary", float(total_salary)],
    ]

    for row in statistics:
        sheet.append(row)

    # Department statistics
    sheet.append([])
    sheet.append(["Department-wise Employee Report"])
    sheet.append([
        "Department",
        "Total Employees",
        "Active Employees",
        "Inactive Employees"
    ])

    department_employee_filter = Q()

    if start_date:
        department_employee_filter &= Q(
            employee__joining_date__gte=start_date
        )

    if end_date:
        department_employee_filter &= Q(
            employee__joining_date__lte=end_date
        )

    departments = Department.objects.annotate(
        total_employees=Count(
            'employee',
            filter=department_employee_filter
        ),
        active_employees=Count(
            'employee',
            filter=department_employee_filter & Q(
                employee__status='Active'
            )
        ),
        inactive_employees=Count(
            'employee',
            filter=department_employee_filter & Q(
                employee__status='Inactive'
            )
        )
    )

    for department in departments:
        sheet.append([
            department.name,
            department.total_employees,
            department.active_employees,
            department.inactive_employees
        ])

    # Style headings
    for row in [3, 9, 10]:
        for cell in sheet[row]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                start_color="4472C4",
                end_color="4472C4",
                fill_type="solid"
            )

    # Column widths
    sheet.column_dimensions['A'].width = 35
    sheet.column_dimensions['B'].width = 22
    sheet.column_dimensions['C'].width = 22
    sheet.column_dimensions['D'].width = 25

    # Response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="Dashboard_Report.xlsx"'
    )

    workbook.save(response)

    return response


from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


@role_required('Admin', 'HR')
def download_employee_import_template(request):

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Employee Import"

    headers = [
        'employee_id',
        'first_name',
        'last_name',
        'email',
        'phone',
        'designation',
        'department',
        'joining_date',
        'salary',
        'status'
    ]

    sheet.append(headers)

    # Example employee row
    sheet.append([
        'EMP001',
        'Rahul',
        'Kumar',
        'rahul@gmail.com',
        '9876543210',
        'Python Developer',
        'IT',
        '2026-01-15',
        25000,
        'Active'
    ])

    # Header styling
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="1F4E78",
            end_color="1F4E78",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    # Column widths
    for column in sheet.columns:
        sheet.column_dimensions[
            column[0].column_letter
        ].width = 22

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="Employee_Import_Template.xlsx"'
    )

    workbook.save(response)

    return response

@role_required('Admin', 'HR')
def import_employees_excel(request):

    from openpyxl import load_workbook
    from datetime import datetime, date
    from decimal import Decimal, InvalidOperation
    from departments.models import Department
    from employees.models import Employee

    if request.method == 'POST':

        excel_file = request.FILES.get('excel_file')

        if not excel_file:
            messages.error(request, "Please select an Excel file.")
            return redirect('import_employees_excel')

        try:
            workbook = load_workbook(
                excel_file,
                data_only=True
            )

            sheet = workbook.active

            # Normalize Excel headings
            headers = [
                str(cell.value).strip().lower().replace(' ', '_')
                if cell.value is not None else ''
                for cell in sheet[1]
            ]

            required_headers = [
                'employee_id',
                'first_name',
                'last_name',
                'email',
                'phone',
                'designation',
                'department',
                'joining_date',
                'salary',
                'status'
            ]

            missing_headers = [
                header for header in required_headers
                if header not in headers
            ]

            if missing_headers:
                messages.error(
                    request,
                    "Missing Excel columns: " + ", ".join(missing_headers)
                )
                return redirect('import_employees_excel')

            column_map = {
                header: headers.index(header)
                for header in required_headers
            }

            imported = 0
            errors = []

            for row_number, row in enumerate(
                sheet.iter_rows(min_row=2, values_only=True),
                start=2
            ):

                if not any(value is not None for value in row):
                    continue

                try:

                    data = {
                        header: row[index]
                        for header, index in column_map.items()
                    }

                    # Required field validation
                    required_fields = [
                        'employee_id',
                        'first_name',
                        'last_name',
                        'email',
                        'phone',
                        'designation',
                        'department',
                        'joining_date',
                        'salary',
                        'status'
                    ]

                    for field in required_fields:
                        if data[field] is None or not str(data[field]).strip():
                            raise ValueError(
                                f"{field.replace('_', ' ').title()} is required."
                            )

                    employee_id = str(data['employee_id']).strip()
                    first_name = str(data['first_name']).strip()
                    last_name = str(data['last_name']).strip()
                    email = str(data['email']).strip()
                    phone = str(data['phone']).strip()
                    designation = str(data['designation']).strip()
                    department_name = str(data['department']).strip()

                    # Duplicate Employee ID
                    if Employee.objects.filter(
                        employee_id=employee_id
                    ).exists():

                        raise ValueError(
                            f"Employee ID '{employee_id}' already exists."
                        )

                    # Duplicate Email
                    if Employee.objects.filter(email__iexact=email).exists():

                        raise ValueError(
                            f"Email '{email}' already exists."
                        )

                    # Department validation
                    department = Department.objects.filter(
                        name__iexact=department_name
                    ).first()

                    if not department:
                        raise ValueError(
                            f"Department '{department_name}' not found."
                        )

                    # Joining date validation
                    joining_date = data['joining_date']

                    if isinstance(joining_date, datetime):
                        joining_date = joining_date.date()

                    elif isinstance(joining_date, date):
                        pass

                    else:
                        joining_date = date.fromisoformat(
                            str(joining_date).strip()
                        )

                    # Salary validation
                    salary = Decimal(str(data['salary']))

                    if not salary.is_finite() or salary < 0:
                        raise ValueError(
                            "Salary must be a valid non-negative number."
                        )

                    # Status validation
                    status = str(data['status']).strip().title()

                    if status not in ['Active', 'Inactive']:
                        raise ValueError(
                            "Status must be Active or Inactive."
                        )

                    # Create employee
                    Employee.objects.create(
                        employee_id=employee_id,
                        first_name=first_name,
                        last_name=last_name,
                        email=email,
                        phone=phone,
                        designation=designation,
                        department=department,
                        joining_date=joining_date,
                        salary=salary,
                        status=status
                    )

                    imported += 1

                except (
                    ValueError,
                    TypeError,
                    InvalidOperation,
                    OverflowError
                ) as error:

                    errors.append(
                        f"Row {row_number}: {error}"
                    )

            # Import result messages
            if imported > 0:
                messages.success(
                    request,
                    f"{imported} employees imported successfully."
                )

            if imported == 0 and not errors:
                messages.warning(
                    request,
                    "No employee records found in the Excel file."
                )

            for error in errors[:10]:
                messages.error(request, error)

            if len(errors) > 10:
                messages.warning(
                    request,
                    f"{len(errors) - 10} additional errors were not displayed."
                )

        except Exception as error:

            messages.error(
                request,
                f"Excel import failed: {error}"
            )

        return redirect('import_employees_excel')

    return render(
        request,
        'employees/import_employees.html'
    )

@role_required('Admin', 'HR')
def export_employees_excel(request):

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from django.http import HttpResponse
    from employees.models import Employee

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Employees"

    # Excel headings
    headers = [
        "Employee ID",
        "First Name",
        "Last Name",
        "Email",
        "Phone",
        "Designation",
        "Department",
        "Joining Date",
        "Salary",
        "Status"
    ]

    sheet.append(headers)

    # Header styling
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="1F4E78",
            end_color="1F4E78",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    # Employee records
    employees = Employee.objects.select_related(
        'department'
    ).all().order_by('employee_id')

    for employee in employees:
        sheet.append([
            employee.employee_id,
            employee.first_name,
            employee.last_name,
            employee.email,
            employee.phone,
            employee.designation,
            employee.department.name,
            employee.joining_date,
            float(employee.salary),
            employee.status
        ])

    # Column widths
    widths = [18, 18, 18, 30, 18, 25, 22, 18, 18, 15]

    for index, width in enumerate(widths, start=1):
        column_letter = sheet.cell(row=1, column=index).column_letter
        sheet.column_dimensions[column_letter].width = width

    # Freeze header row
    sheet.freeze_panes = "A2"

    # Download response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="Employee_Details.xlsx"'
    )

    workbook.save(response)

    return response

@role_required('Admin', 'HR')
@require_POST
def bulk_update_employee_status(request):

    employee_ids = request.POST.getlist('employee_ids')
    new_status = request.POST.get('new_status')

    if not employee_ids:
        messages.warning(request, 'Please select at least one employee.')
        return redirect('employee_list')

    if new_status not in ['Active', 'Inactive']:
        messages.error(request, 'Invalid employee status.')
        return redirect('employee_list')

    updated_count = Employee.objects.filter(
        id__in=employee_ids
    ).update(status=new_status)

    messages.success(
        request,
        f'{updated_count} employees updated to {new_status} successfully.'
    )

    return redirect('employee_list')

@role_required('Admin', 'HR')
def employee_id_card(request, id):

    employee = get_object_or_404(Employee, id=id)

    # Use laptop's network IP instead of 127.0.0.1
    verification_path = reverse(
        'verify_employee',
        args=[employee.employee_id]
    )

    verification_url = (
        f"http://192.168.187.110:8000{verification_path}"
    )

    # Generate QR Code
    qr = qrcode.make(verification_url)

    buffer = BytesIO()
    qr.save(buffer, format='PNG')

    qr_image = base64.b64encode(
        buffer.getvalue()
    ).decode('utf-8')

    return render(request, 'employees/employee_id_card.html', {
        'employee': employee,
        'qr_image': qr_image
    })

def verify_employee(request, employee_id):
    employee = get_object_or_404(
        Employee.objects.select_related('department'),
        employee_id=employee_id
    )

    return render(request, 'employees/verify_employee.html', {
        'employee': employee
    })

@role_required('Admin', 'HR')
def download_employee_id_card_pdf(request, id):

    employee = get_object_or_404(Employee, id=id)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="ID_Card_{employee.employee_id}.pdf"'
    )

    # ID card dimensions: 3.375 x 2.125 inches
    width = 3.375 * 72
    height = 2.125 * 72

    pdf = canvas.Canvas(response, pagesize=(width, height))

    # Background
    pdf.setFillColor(colors.white)
    pdf.roundRect(5, 5, width - 10, height - 10, 10, fill=1)

    # Header
    pdf.setFillColor(colors.HexColor('#172554'))
    pdf.roundRect(5, height - 65, width - 10, 60, 8, fill=1)

    pdf.setFillColor(colors.white)
    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawCentredString(width / 2, height - 30, 'SMART EMPLOYEE SYSTEM')

    pdf.setFont('Helvetica', 7)
    pdf.drawCentredString(width / 2, height - 44, 'EMPLOYEE IDENTITY CARD')

    # Employee Photo
    if employee.profile_photo:
        try:
            employee.profile_photo.open('rb')
            photo = ImageReader(employee.profile_photo)
            pdf.drawImage(
                photo, 15, height - 155,
                width=75, height=75,
                preserveAspectRatio=True,
                mask='auto'
            )
            employee.profile_photo.close()
        except Exception:
            pass

    # Employee Details
    pdf.setFillColor(colors.HexColor('#172554'))
    pdf.setFont('Helvetica-Bold', 10)
    pdf.drawString(100, height - 85, employee.first_name + ' ' + employee.last_name)

    pdf.setFillColor(colors.black)
    pdf.setFont('Helvetica', 8)

    pdf.drawString(100, height - 102, f'ID: {employee.employee_id}')
    pdf.drawString(100, height - 117, f'Designation: {employee.designation}')
    pdf.drawString(100, height - 132, f'Department: {employee.department}')

    pdf.drawString(15, 35, f'Email: {employee.email}')
    pdf.drawString(15, 20, f'Status: {employee.status}')

    # Generate Verification QR Code
    verification_url = request.build_absolute_uri(
        reverse('verify_employee', args=[employee.employee_id])
    )

    qr = qrcode.make(verification_url)
    qr_buffer = BytesIO()
    qr.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)

    qr_image = ImageReader(qr_buffer)

    pdf.drawImage(
        qr_image,
        width - 85,
        15,
        width=65,
        height=65
    )

    pdf.save()

    return response


@role_required('Admin', 'HR')
def employee_documents(request, id):

    employee = get_object_or_404(Employee, id=id)

    documents = EmployeeDocument.objects.filter(
        employee=employee
    ).order_by('-uploaded_at')

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        documents = documents.filter(
            Q(employee__first_name__icontains=search) |
            Q(employee__last_name__icontains=search) |
            Q(employee__employee_id__icontains=search)
        )

    # Document type filter
    document_type = request.GET.get('document_type', '')

    if document_type:
        documents = documents.filter(
            document_type=document_type
        )

    # Expiry status filter
    expiry_status = request.GET.get('expiry_status', '')

    today = timezone.localdate()
    today_plus_30 = today + timedelta(days=30)

    if expiry_status == 'Expired':
        documents = documents.filter(
            is_current=True,
            expiry_date__lt=today
        )

    elif expiry_status == 'Expiring Soon':
        documents = documents.filter(
            is_current=True,
            expiry_date__gte=today,
            expiry_date__lte=today_plus_30
        )

    elif expiry_status == 'Valid':
        documents = documents.filter(
            is_current=True,
            expiry_date__gt=today_plus_30
        )

    elif expiry_status == 'No Expiry':
        documents = documents.filter(
            is_current=True,
            expiry_date__isnull=True
        )

    # Upload date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        documents = documents.filter(
            uploaded_at__date__gte=start_date
        )

    if end_date:
        documents = documents.filter(
            uploaded_at__date__lte=end_date
        )

    return render(
        request,
        'employees/employee_documents.html',
        {
            'employee': employee,
            'documents': documents,
            'today': today,
            'today_plus_30': today_plus_30,
            'search': search,
            'selected_document_type': document_type,
            'selected_expiry_status': expiry_status,
            'start_date': start_date,
            'end_date': end_date,
            'document_types': EmployeeDocument.DOCUMENT_TYPES,
        }
    )


@role_required('Admin', 'HR')
def global_document_search(request):

    documents = EmployeeDocument.objects.select_related(
        'employee'
    ).all().order_by('-uploaded_at')

    # Search employee and document details
    search = request.GET.get('search', '').strip()

    if search:
        documents = documents.filter(
        Q(employee__first_name__icontains=search) |
        Q(employee__last_name__icontains=search) |
        Q(employee__employee_id__iexact=search) |
        Q(employee__employee_id__icontains=search) |
        Q(document_type__icontains=search) |
        Q(description__icontains=search)
    )

    # Employee filter
    employee_id = request.GET.get('employee', '')

    if employee_id:
        documents = documents.filter(
            employee_id=employee_id
        )

    # Document type filter
    document_type = request.GET.get('document_type', '')

    if document_type:
        documents = documents.filter(
            document_type=document_type
        )

    # Expiry status filter
    expiry_status = request.GET.get('expiry_status', '')

    today = timezone.localdate()
    today_plus_30 = today + timedelta(days=30)

    if expiry_status == 'Expired':
        documents = documents.filter(
            is_current=True,
            expiry_date__lt=today
        )

    elif expiry_status == 'Expiring Soon':
        documents = documents.filter(
            is_current=True,
            expiry_date__gte=today,
            expiry_date__lte=today_plus_30
        )

    elif expiry_status == 'Valid':
        documents = documents.filter(
            is_current=True,
            expiry_date__gt=today_plus_30
        )

    elif expiry_status == 'No Expiry':
        documents = documents.filter(
            is_current=True,
            expiry_date__isnull=True
        )

    # Upload date filters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        documents = documents.filter(
            uploaded_at__date__gte=start_date
        )

    if end_date:
        documents = documents.filter(
            uploaded_at__date__lte=end_date
        )

    employees = Employee.objects.all().order_by('first_name')

    paginator = Paginator(documents, 10)
    page_number = request.GET.get('page')
    documents = paginator.get_page(page_number)

    return render(
        request,
        'employees/global_document_search.html',
        {
            'documents': documents,
            'employees': employees,
            'document_types': EmployeeDocument.DOCUMENT_TYPES,
            'search': search,
            'selected_employee': employee_id,
            'selected_document_type': document_type,
            'selected_expiry_status': expiry_status,
            'start_date': start_date,
            'end_date': end_date,
            'today': today,
            'today_plus_30': today_plus_30,
            'paginator': paginator,
        }
    )



@role_required('Admin', 'HR')
def document_renewal_history(request, document_id):

    document = get_object_or_404(
        EmployeeDocument,
        id=document_id
    )

    # Find the original version
    root_document = document

    while root_document.previous_version:
        root_document = root_document.previous_version

    # Collect all versions in order
    history = []
    current_version = root_document

    while current_version:
        history.append(current_version)

        current_version = current_version.renewed_versions.order_by(
            '-uploaded_at'
        ).first()

    return render(
        request,
        'employees/document_renewal_history.html',
        {
            'employee': document.employee,
            'document': document,
            'history': history,
        }
    )


@role_required('Admin', 'HR')
def upload_employee_document(request, id):
    employee = get_object_or_404(Employee, id=id)

    if request.method == 'POST':
        form = EmployeeDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.employee = employee
            document.save()
            messages.success(request, 'Employee document uploaded successfully!')
            return redirect('employee_documents', id=employee.id)
    else:
        form = EmployeeDocumentForm()

    return render(request, 'employees/upload_document.html', {
        'employee': employee,
        'form': form,
    })


@role_required('Admin', 'HR')
@transaction.atomic
def renew_employee_document(request, document_id):

    old_document = get_object_or_404(
        EmployeeDocument,
        id=document_id,
        is_current=True
    )

    if request.method == 'POST':

        form = RenewalDocumentForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            new_document = form.save(commit=False)

            new_document.employee = old_document.employee
            new_document.document_type = old_document.document_type
            new_document.previous_version = old_document
            new_document.is_current = True

            new_document.save()

            old_document.is_current = False
            old_document.save(update_fields=['is_current'])

            messages.success(
                request,
                'Document renewed successfully! Previous version has been preserved.'
            )

            return redirect(
                'employee_documents',
                id=old_document.employee.id
            )

    else:
        form = RenewalDocumentForm()

    return render(
        request,
        'employees/renew_document.html',
        {
            'employee': old_document.employee,
            'document': old_document,
            'form': form,
        }
    )


@role_required('Admin', 'HR')
def download_employee_document(request, document_id):

    document = get_object_or_404(
        EmployeeDocument,
        id=document_id
    )
    log_document_access(request, document, 'DOWNLOAD')

    return FileResponse(
        document.document_file.open('rb'),
        as_attachment=True,
        filename=document.document_file.name.split('/')[-1]
    )

@role_required('Admin', 'HR')
def preview_employee_document(request, document_id):

    document = get_object_or_404(
        EmployeeDocument,
        id=document_id
    )

    content_type, _ = mimetypes.guess_type(
        document.document_file.name
    )

    allowed_types = [
        'application/pdf',
        'image/jpeg',
        'image/png',
    ]

    if content_type not in allowed_types:
        messages.error(
            request,
            'Preview is available only for PDF, JPG, JPEG and PNG files.'
        )
        return redirect(
            'employee_documents',
            id=document.employee.id
        )

    try:
        file = document.document_file.open('rb')
    except (FileNotFoundError, OSError):
        messages.error(request, 'Document file could not be found.')
        return redirect(
            'employee_documents',
            id=document.employee.id
        )
    log_document_access(request, document, 'VIEW')

    return FileResponse(
        file,
        as_attachment=False,
        filename=document.document_file.name.split('/')[-1],
        content_type=content_type
    )

@role_required('Admin', 'HR')
@require_POST
def delete_employee_document(request, document_id):

    document = get_object_or_404(
        EmployeeDocument,
        id=document_id
    )

    employee_id = document.employee.id

    if document.document_file:
        document.document_file.delete(save=False)

    document.delete()

    messages.success(
        request,
        'Employee document deleted successfully!'
    )

    return redirect(
        'employee_documents',
        id=employee_id
    )

# ---------------------------------------------------------
# EMPLOYEE DOCUMENT EXPIRY REPORT
# ---------------------------------------------------------

def _get_document_expiry_report_rows(request):
    """
    Return employee documents with a calculated expiry status.
    Supported status filters: Expired, Expiring Soon, Valid, No Expiry.
    """
    from datetime import timedelta
    from django.utils import timezone

    today = timezone.localdate()
    today_plus_30 = today + timedelta(days=30)

    documents = EmployeeDocument.objects.filter(
    is_current=True
    ).select_related('employee')
    selected_status = request.GET.get('status', '').strip()

    report_rows = []

    for document in documents:
        if document.expiry_date is None:
            status = 'No Expiry'
        elif document.expiry_date < today:
            status = 'Expired'
        elif document.expiry_date <= today_plus_30:
            status = 'Expiring Soon'
        else:
            status = 'Valid'

        if selected_status and selected_status != status:
            continue

        report_rows.append({
            'document': document,
            'status': status,
        })

    return report_rows, selected_status


@role_required('Admin', 'HR')
def document_expiry_report(request):
    report_rows, selected_status = _get_document_expiry_report_rows(request)

    return render(request, 'employees/document_expiry_report.html', {
        'report_rows': report_rows,
        'selected_status': selected_status,
        'total_documents': len(report_rows),
    })


@role_required('Admin', 'HR')
def export_document_expiry_excel(request):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from django.http import HttpResponse

    report_rows, selected_status = _get_document_expiry_report_rows(request)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Document Expiry Report"

    headers = [
        "Employee ID",
        "Employee Name",
        "Document Type",
        "Expiry Date",
        "Uploaded Date",
        "Status",
        "Description",
    ]
    sheet.append(headers)

    for row in report_rows:
        document = row['document']
        employee = document.employee

        sheet.append([
            employee.employee_id,
            f"{employee.first_name} {employee.last_name}",
            document.document_type,
            document.expiry_date,
            document.uploaded_at.date() if document.uploaded_at else None,
            row['status'],
            document.description or "",
        ])

    header_fill = PatternFill(
        fill_type="solid",
        start_color="1F4E78",
        end_color="1F4E78",
    )

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    column_widths = {
        "A": 18,
        "B": 28,
        "C": 22,
        "D": 18,
        "E": 18,
        "F": 20,
        "G": 40,
    }

    for column, width in column_widths.items():
        sheet.column_dimensions[column].width = width

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    filename = "Employee_Document_Expiry_Report.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    workbook.save(response)
    return response

@role_required('Admin', 'HR')
@require_POST
def bulk_download_documents(request):
    selected_ids = request.POST.getlist('selected_documents')

    if not selected_ids:
        messages.error(request, 'Please select at least one document.')
        return redirect('global_document_search')

    documents = EmployeeDocument.objects.filter(id__in=selected_ids)

    if not documents.exists():
        messages.error(request, 'No documents found.')
        return redirect('global_document_search')

    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for document in documents:
            try:
                with document.document_file.open('rb') as file:
                    filename = document.document_file.name.split('/')[-1]

                    archive_name = (
                        f"{document.employee.employee_id}_"
                        f"{document.id}_{filename}"
                    )

                    zip_file.writestr(archive_name, file.read())

            except (FileNotFoundError, OSError):
                continue

    zip_buffer.seek(0)

    response = HttpResponse(
        zip_buffer.getvalue(),
        content_type='application/zip'
    )
    response['Content-Disposition'] = (
        'attachment; filename="employee_documents.zip"'
    )

    return response

def log_document_access(request, document, action):

    ip_address = request.META.get('HTTP_X_FORWARDED_FOR')

    if ip_address:
        ip_address = ip_address.split(',')[0].strip()
    else:
        ip_address = request.META.get('REMOTE_ADDR')

    DocumentAccessLog.objects.create(
        document=document,
        user=request.user,
        action=action,
        ip_address=ip_address
    )


@role_required('Admin', 'HR')
def document_access_report(request):

    logs = DocumentAccessLog.objects.select_related(
        'document',
        'document__employee',
        'user'
    ).all().order_by('-accessed_at')

    search = request.GET.get('search', '').strip()
    action = request.GET.get('action', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if search:
        logs = logs.filter(
            Q(user__username__icontains=search) |
            Q(ip_address__icontains=search) |
            Q(document__employee__employee_id__icontains=search) |
            Q(document__employee__first_name__icontains=search) |
            Q(document__employee__last_name__icontains=search)
        )

    if action:
        logs = logs.filter(action=action)

    if start_date:
        logs = logs.filter(accessed_at__date__gte=start_date)

    if end_date:
        logs = logs.filter(accessed_at__date__lte=end_date)

    paginator = Paginator(logs, 10)
    page_number = request.GET.get('page')
    logs = paginator.get_page(page_number)

    return render(
        request,
        'employees/document_access_report.html',
        {
            'logs': logs,
            'search': search,
            'selected_action': action,
            'start_date': start_date,
            'end_date': end_date,
        }
    )



@role_required('Admin', 'HR')
def export_document_access_excel(request):

    logs = DocumentAccessLog.objects.select_related(
        'document',
        'document__employee',
        'user'
    ).all().order_by('-accessed_at')

    search = request.GET.get('search', '').strip()
    action = request.GET.get('action', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if search:
        logs = logs.filter(
            Q(user__username__icontains=search) |
            Q(ip_address__icontains=search) |
            Q(document__employee__employee_id__icontains=search) |
            Q(document__employee__first_name__icontains=search) |
            Q(document__employee__last_name__icontains=search)
        )

    if action:
        logs = logs.filter(action=action)

    if start_date:
        logs = logs.filter(accessed_at__date__gte=start_date)

    if end_date:
        logs = logs.filter(accessed_at__date__lte=end_date)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Document Access Logs"

    ws.append([
        "Employee ID",
        "Employee Name",
        "Document Type",
        "Username",
        "Action",
        "IP Address",
        "Accessed At",
    ])

    for log in logs:

        if log.document:
            employee = log.document.employee
            employee_id = employee.employee_id
            employee_name = f"{employee.first_name} {employee.last_name}"
            document_type = log.document.document_type
        else:
            employee_id = ""
            employee_name = "Deleted document"
            document_type = ""

        ws.append([
            employee_id,
            employee_name,
            document_type,
            log.user.username if log.user else "Deleted user",
            log.get_action_display(),
            log.ip_address or "",
            log.accessed_at.strftime("%d-%m-%Y %I:%M %p"),
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="document_access_report.xlsx"'
    )

    wb.save(response)

    return response



@role_required('Admin', 'HR')
def document_access_analytics(request):

    logs = DocumentAccessLog.objects.select_related(
        'document',
        'document__employee'
    ).all()

    total_views = logs.filter(action='VIEW').count()
    total_downloads = logs.filter(action='DOWNLOAD').count()
    total_accesses = logs.count()

    # Most accessed employees
    employee_stats = (
        logs.filter(document__isnull=False)
        .values(
            'document__employee__employee_id',
            'document__employee__first_name',
            'document__employee__last_name'
        )
        .annotate(total_accesses=Count('id'))
        .order_by('-total_accesses')[:10]
    )

    # Most accessed document types
    document_type_stats = (
        logs.filter(document__isnull=False)
        .values('document__document_type')
        .annotate(total_accesses=Count('id'))
        .order_by('-total_accesses')
    )

    # Daily access activity (last 7 days)
    today = timezone.localdate()
    seven_days_ago = today - timedelta(days=6)

    daily_stats = (
        logs.filter(accessed_at__date__gte=seven_days_ago)
        .annotate(access_date=TruncDate('accessed_at'))
        .values('access_date')
        .annotate(total_accesses=Count('id'))
        .order_by('access_date')
    )

    daily_labels = [
        item['access_date'].strftime('%d %b')
        for item in daily_stats
    ]

    daily_values = [
        item['total_accesses']
        for item in daily_stats
    ]

    return render(
        request,
        'employees/document_access_analytics.html',
        {
            'total_views': total_views,
            'total_downloads': total_downloads,
            'total_accesses': total_accesses,
            'employee_stats': employee_stats,
            'document_type_stats': document_type_stats,
            'daily_labels': daily_labels,
            'daily_values': daily_values,
        }
    )


@role_required('Admin', 'HR')
def export_document_access_analytics_pdf(request):

    logs = DocumentAccessLog.objects.select_related(
        'document',
        'document__employee',
        'user'
    ).all().order_by('-accessed_at')

    total_accesses = logs.count()
    total_views = logs.filter(action='VIEW').count()
    total_downloads = logs.filter(action='DOWNLOAD').count()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="document_access_analytics.pdf"'
    )

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph(
            "Employee Document Access Analytics Report",
            styles['Title']
        )
    )

    elements.append(Spacer(1, 20))

    elements.append(Paragraph(
        f"Total Accesses: {total_accesses}",
        styles['Heading2']
    ))

    elements.append(Paragraph(
        f"Total Views: {total_views}",
        styles['Normal']
    ))

    elements.append(Paragraph(
        f"Total Downloads: {total_downloads}",
        styles['Normal']
    ))

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph("Document Access Details", styles['Heading2'])
    )

    data = [[
        'Employee ID',
        'Employee Name',
        'Document Type',
        'Username',
        'Action',
        'IP Address',
        'Accessed At'
    ]]

    for log in logs:

        if log.document:
            employee = log.document.employee
            employee_id = employee.employee_id
            employee_name = (
                f"{employee.first_name} {employee.last_name}"
            )
            document_type = log.document.document_type
        else:
            employee_id = "-"
            employee_name = "Deleted document"
            document_type = "-"

        data.append([
            employee_id,
            employee_name,
            document_type,
            log.user.username if log.user else "Deleted user",
            log.get_action_display(),
            log.ip_address or "-",
            log.accessed_at.strftime("%d-%m-%Y %I:%M %p")
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[65, 100, 90, 75, 65, 90, 105]
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    elements.append(table)

    doc.build(elements)

    return response

