from django.urls import path
from . import views

app_name = 'intraAuditApp'
urlpatterns = [
    path('service/<int:service_id>/', views.upload, name="upload"),
    path('api/process-audit/', views.process_audit_view, name='process_audit_api'),
    path('api/save-audit/', views.save_audit_view, name='save_audit_api'),
    path('api/download-audit-pdf/', views.download_audit_pdf_view, name='download_audit_pdf_api'),
    path('saved-audits/', views.saved_audits_view, name='saved_audits'),
    path('api/audit/<int:audit_id>/', views.view_audit_detail, name='view_audit_detail'),
    path('api/audit/<int:audit_id>/delete/', views.delete_audit_view, name='delete_audit'),
]