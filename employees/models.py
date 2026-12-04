from django.db import models
from departments.models import Department

class Employee(models.Model):

    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]

    employee_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    designation = models.CharField(max_length=100)

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT
    )

    joining_date = models.DateField()
    salary = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Active'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    profile_photo = models.ImageField(
    upload_to='employee_photos/',
    blank=True,
    null=True
)
    

class EmployeeDocument(models.Model):

    DOCUMENT_TYPES = [
        ('Resume', 'Resume'),
        ('PAN', 'PAN Card'),
        ('Education', 'Educational Certificate'),
        ('Experience', 'Experience Letter'),
        ('Offer', 'Offer Letter'),
        ('Other', 'Other'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='documents'
    )

    document_type = models.CharField(
        max_length=50,
        choices=DOCUMENT_TYPES
    )

    document_file = models.FileField(
        upload_to='employee_documents/'
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    expiry_date = models.DateField(
        blank=True,
        null=True
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    # Document Renewal History
    previous_version = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='renewed_versions'
    )

    is_current = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.employee.employee_id} - {self.document_type}"


from django.conf import settings


class DocumentAccessLog(models.Model):

    ACTION_CHOICES = [
        ('VIEW', 'Viewed'),
        ('DOWNLOAD', 'Downloaded'),
    ]

    document = models.ForeignKey(
        EmployeeDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='access_logs'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='document_access_logs'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    accessed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} - {self.accessed_at}"
