from accounts.models import EmployeeAccount
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from departments.models import Department
from employees.models import Employee


class EmployeeDashboardTests(TestCase):
    def test_dashboard_redirects_when_user_has_no_employee_account(self):
        user = User.objects.create_user(username='unlinked')
        self.client.force_login(user)

        response = self.client.get(reverse('employee_dashboard'), follow=True)

        self.assertRedirects(response, reverse('employee_login'))
        self.assertContains(response, 'No employee profile is linked to this account')

    def test_dashboard_renders_when_employee_has_no_attendance_today(self):
        user = User.objects.create_user(username='linked')
        department, _ = Department.objects.get_or_create(name='Engineering')
        employee = Employee.objects.create(
            employee_id='EMP-001',
            first_name='Ada',
            last_name='Lovelace',
            email='ada@example.com',
            phone='1234567890',
            designation='Engineer',
            department=department,
            joining_date=timezone.localdate(),
            salary='50000',
        )
        EmployeeAccount.objects.create(user=user, employee=employee)
        self.client.force_login(user)

        response = self.client.get(reverse('employee_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['today_attendance'])
