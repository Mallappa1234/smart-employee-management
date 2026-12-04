from django.db import models

# Create your models here.
from django.db import models
from employees.models import Employee

class Payroll(models.Model):

    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT
    )

    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()

    basic_salary = models.DecimalField(
        max_digits=10, decimal_places=2
    )

    allowances = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )

    deductions = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )

    net_salary = models.DecimalField(
        max_digits=10, decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['employee', 'month', 'year'],
                name='unique_employee_month_payroll'
            )
        ]

    def __str__(self):
        return f"{self.employee} - {self.month}/{self.year}"