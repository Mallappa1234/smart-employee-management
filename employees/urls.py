
from django.urls import path
from . import views

urlpatterns = [
    path('', views.employee_list, name='employee_list'),
    path('add/', views.add_employee, name='add_employee'),
    path('edit/<int:id>/', views.edit_employee, name='edit_employee'),
    path('delete/<int:id>/', views.delete_employee, name='delete_employee'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/pdf/', views.download_dashboard_pdf, name='download_dashboard_pdf'),
    path('dashboard/excel/', views.download_dashboard_excel, name='download_dashboard_excel'),

    # Employee profiles
    path('profile/<int:id>/', views.employee_profile, name='employee_profile'),
    path('download-pdf/<int:id>/', views.download_employee_pdf, name='download_employee_pdf'),

    # Employee import and export
  path(
    'import/template/',
    views.download_employee_import_template,
    name='download_employee_import_template'
),

path(
    'import/',
    views.import_employees_excel,
    name='import_employees_excel'
),

path(
    'export/excel/',
    views.export_employees_excel,
    name='export_employees_excel'
),

    # Bulk actions
    path('employees/bulk-delete/', views.bulk_delete_employees, name='bulk_delete_employees'),
    path('employees/bulk-update-status/', views.bulk_update_employee_status, name='bulk_update_employee_status'),

    # Employee ID card
    path('<int:id>/id-card/', views.employee_id_card, name='employee_id_card'),
    path('verify/<str:employee_id>/', views.verify_employee, name='verify_employee'),
    path('download-id-card/<int:id>/', views.download_employee_id_card_pdf, name='download_employee_id_card_pdf'),

    # Employee documents
    path('<int:id>/documents/', views.employee_documents, name='employee_documents'),
    path('<int:id>/upload-document/', views.upload_employee_document, name='upload_employee_document'),
    path('documents/download/<int:document_id>/', views.download_employee_document, name='download_employee_document'),
    path('documents/delete/<int:document_id>/', views.delete_employee_document, name='delete_employee_document'),
    path(
    'documents/renew/<int:document_id>/',
    views.renew_employee_document,
    name='renew_employee_document'
),

    # Document expiry report
    path('documents/expiry-report/', views.document_expiry_report, name='document_expiry_report'),
    path('documents/expiry-report/export/', views.export_document_expiry_excel, name='export_document_expiry_excel'),


path(
    'documents/history/<int:document_id>/',
    views.document_renewal_history,
    name='document_renewal_history'
),

path(
    'documents/preview/<int:document_id>/',
    views.preview_employee_document,
    name='preview_employee_document'
),
# Global Employee Document Search
path(
    'documents/global-search/',
    views.global_document_search,
    name='global_document_search'
),

path(
    'documents/bulk-download/',
    views.bulk_download_documents,
    name='bulk_download_documents'
),

path(
    'documents/access-report/',
    views.document_access_report,
    name='document_access_report'
),
path(
    'documents/access-report/export/',
    views.export_document_access_excel,
    name='export_document_access_excel'
),

path(
    'documents/access-analytics/',
    views.document_access_analytics,
    name='document_access_analytics'
),

path(
    'documents/access-analytics/pdf/',
    views.export_document_access_analytics_pdf,
    name='export_document_access_analytics_pdf'
),
]

