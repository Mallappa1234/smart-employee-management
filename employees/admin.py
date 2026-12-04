
from django.contrib import admin
from .models import Employee, EmployeeDocument, DocumentAccessLog


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'first_name', 'last_name', 'email')
    search_fields = ('employee_id', 'first_name', 'last_name', 'email')


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = (
        'employee',
        'document_type',
        'is_current',
        'uploaded_at',
    )
    list_filter = ('document_type', 'is_current')
    search_fields = (
        'employee__employee_id',
        'employee__first_name',
        'employee__last_name',
    )


@admin.register(DocumentAccessLog)
class DocumentAccessLogAdmin(admin.ModelAdmin):

    list_display = (
        'document',
        'user',
        'action',
        'ip_address',
        'accessed_at',
    )

    list_filter = ('action', 'accessed_at')

    search_fields = (
        'user__username',
        'document__employee__employee_id',
        'document__document_type',
        'ip_address',
    )

    readonly_fields = (
        'document',
        'user',
        'action',
        'ip_address',
        'accessed_at',
    )

    ordering = ('-accessed_at',)
