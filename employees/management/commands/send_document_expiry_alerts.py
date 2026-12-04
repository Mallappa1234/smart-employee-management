
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from employees.models import EmployeeDocument


class Command(BaseCommand):

    help = "Send daily employee document expiry alerts"

    def handle(self, *args, **kwargs):

        today = timezone.localdate()
        today_plus_30 = today + timedelta(days=30)

        # Only current document versions
        expired_documents = EmployeeDocument.objects.filter(
            is_current=True,
            expiry_date__lt=today
        ).select_related('employee')

        expiring_documents = EmployeeDocument.objects.filter(
            is_current=True,
            expiry_date__gte=today,
            expiry_date__lte=today_plus_30
        ).select_related('employee')

        if not expired_documents.exists() and not expiring_documents.exists():
            self.stdout.write(
                self.style.SUCCESS(
                    "No document expiry alerts today."
                )
            )
            return

        message = "EMPLOYEE DOCUMENT EXPIRY REPORT\n\n"

        message += "EXPIRED DOCUMENTS:\n"

        for document in expired_documents:
            employee = document.employee

            message += (
                f"\nEmployee: {employee.first_name} {employee.last_name}"
                f"\nEmployee ID: {employee.employee_id}"
                f"\nDocument: {document.document_type}"
                f"\nExpiry Date: {document.expiry_date}\n"
            )

        message += "\nDOCUMENTS EXPIRING WITHIN 30 DAYS:\n"

        for document in expiring_documents:
            employee = document.employee

            message += (
                f"\nEmployee: {employee.first_name} {employee.last_name}"
                f"\nEmployee ID: {employee.employee_id}"
                f"\nDocument: {document.document_type}"
                f"\nExpiry Date: {document.expiry_date}\n"
            )

        recipient = settings.EMAIL_HOST_USER

        send_mail(
            subject="Employee Document Expiry Alert",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Document expiry alert email sent successfully."
            )
        )
