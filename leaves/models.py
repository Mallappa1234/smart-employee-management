from django.db import models

# Create your models here.
from django.db import models
from employees.models import Employee
from django.db.models.signals import post_save
from django.dispatch import receiver

class Leave(models.Model):

    LEAVE_TYPES = [
        ('Casual', 'Casual Leave'),
        ('Sick', 'Sick Leave'),
        ('Paid', 'Paid Leave'),
        ('Emergency', 'Emergency Leave'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE
    )

    leave_type = models.CharField(
        max_length=20,
        choices=LEAVE_TYPES
    )

    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    applied_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee} - {self.leave_type}"

    
class LeaveBalance(models.Model):

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name='leave_balance'
    )

    casual_leave = models.PositiveIntegerField(default=12)

    sick_leave = models.PositiveIntegerField(default=10)

    paid_leave = models.PositiveIntegerField(default=15)

    emergency_leave = models.PositiveIntegerField(default=3)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.employee} - Leave Balance"

@receiver(post_save, sender=Employee)
def create_employee_leave_balance(sender, instance, created, **kwargs):

    if created:
        LeaveBalance.objects.get_or_create(
            employee=instance
        )