"""
IntraAudit Application Views
Copyright (c) 2025 Connor Stevenson. All Rights Reserved.
Email: connordstevenson1@gmail.com

This file is part of proprietary software. Unauthorized copying, modification,
distribution, or use is strictly prohibited.
"""

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from .intraTransfers import TransferManager
from .models import Audit
from django.conf import settings
from django.contrib.auth.decorators import login_required
from accounts.decorators import user_has_service_access
import json
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from io import BytesIO

#import fitz  # PyMuPDF library for reading PDFs

# How render works:
#  return render(request, 'my_app/home.html', context)
#  - request: The HTTP request object (has lots of important info like user, session, etc)
#  - 'my_app/home.html': The template to render (where we will display it)
#  - context: A dictionary containing data to pass to the template (what to replace the blocks in template with -- optional)

# Create your views here.
@login_required
@user_has_service_access
def upload(request, service_id):
    # This is the view function for the upload page
    # We can pass data to the template using a context dictionary
    context = {
        'title': 'Upload Page',
        'message': 'Welcome to the IntraAudit App Upload Page!',
        'service_id': service_id
    }

    # Render the template with the context
    return render(request, 'intraAuditApp/upload.html', context)

@require_POST
def process_audit_view(request):
    uploaded_files = request.FILES.getlist('pdfs') # The name 'pdfs' must match the JS FormData
    if not uploaded_files:
        return JsonResponse({'error': 'No files were uploaded.'}, status=400)

    transactions = TransferManager()
    final_audit = transactions.process_files(uploaded_files)

    return JsonResponse({'audit': final_audit})

@login_required
@require_POST
def save_audit_view(request):
    """Save an audit to the user's account"""
    try:
        data = json.loads(request.body)
        audit_name = data.get('name')
        audit_data = data.get('audit_data')

        if not audit_name or not audit_data:
            return JsonResponse({'error': 'Missing name or audit data'}, status=400)

        # Create the audit in the database
        audit = Audit.objects.create(
            user=request.user,
            name=audit_name,
            audit_data=audit_data
        )

        return JsonResponse({
            'success': True,
            'message': 'Audit saved successfully',
            'audit_id': audit.id
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
def download_audit_pdf_view(request):
    """Generate and download audit as PDF"""
    try:
        data = json.loads(request.body)
        audit_data = data.get('audit_data')

        if not audit_data:
            return JsonResponse({'error': 'Missing audit data'}, status=400)

        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()

        # Title
        title = Paragraph("Audit Report", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 12))

        # Missing Transfers
        elements.append(Paragraph("Missing Transfers", styles['Heading2']))
        elements.append(Spacer(1, 6))
        if audit_data.get('unreciprocated') and len(audit_data['unreciprocated']) > 0:
            missing_data = [['Reporting Store', 'Target Store', 'Direction', 'Amount', 'Date']]
            for row in audit_data['unreciprocated']:
                missing_data.append([str(row[0]), str(row[1]), str(row[2]), f'${row[3]:.2f}', str(row[4])])

            missing_table = Table(missing_data)
            missing_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(missing_table)
        else:
            elements.append(Paragraph("None found", styles['Normal']))
        elements.append(Spacer(1, 12))

        # Mismatched Transfers
        elements.append(Paragraph("Mismatched Transfers", styles['Heading2']))
        elements.append(Spacer(1, 6))
        if audit_data.get('mismatched') and len(audit_data['mismatched']) > 0:
            mismatched_data = [['Store A', 'Amount A', 'Date A', 'Direction', 'Store B', 'Amount B', 'Date B']]
            for row in audit_data['mismatched']:
                mismatched_data.append([
                    str(row[0]), f'${row[1]:.2f}', str(row[2]), str(row[6]),
                    str(row[3]), f'${row[4]:.2f}', str(row[5])
                ])

            mismatched_table = Table(mismatched_data)
            mismatched_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(mismatched_table)
        else:
            elements.append(Paragraph("None found", styles['Normal']))
        elements.append(Spacer(1, 12))

        # Matched Transfers
        elements.append(Paragraph("Matched Transfers", styles['Heading2']))
        elements.append(Spacer(1, 6))
        if audit_data.get('matched') and len(audit_data['matched']) > 0:
            matched_data = [['Store A', 'Amount A', 'Date A', 'Direction', 'Store B', 'Amount B', 'Date B']]
            for row in audit_data['matched']:
                matched_data.append([
                    str(row[0]), f'${row[1]:.2f}', str(row[2]), str(row[6]),
                    str(row[3]), f'${row[4]:.2f}', str(row[5])
                ])

            matched_table = Table(matched_data)
            matched_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(matched_table)
        else:
            elements.append(Paragraph("None found", styles['Normal']))

        # Build PDF
        doc.build(elements)

        # Get PDF from buffer
        pdf = buffer.getvalue()
        buffer.close()

        # Return as response
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="audit_report.pdf"'
        return response

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def saved_audits_view(request):
    """Display all saved audits for the current user"""
    audits = Audit.objects.filter(user=request.user)
    context = {
        'audits': audits,
        'title': 'Saved Audits'
    }
    return render(request, 'intraAuditApp/saved_audits.html', context)

@login_required
def view_audit_detail(request, audit_id):
    """View a specific saved audit"""
    try:
        audit = Audit.objects.get(id=audit_id, user=request.user)
        return JsonResponse({
            'success': True,
            'audit': {
                'id': audit.id,
                'name': audit.name,
                'created_at': audit.created_at.isoformat(),
                'audit_data': audit.audit_data
            }
        })
    except Audit.DoesNotExist:
        return JsonResponse({'error': 'Audit not found'}, status=404)

@login_required
@require_POST
def delete_audit_view(request, audit_id):
    """Delete a saved audit"""
    try:
        audit = Audit.objects.get(id=audit_id, user=request.user)
        audit_name = audit.name
        audit.delete()
        return JsonResponse({
            'success': True,
            'message': f'Audit "{audit_name}" deleted successfully'
        })
    except Audit.DoesNotExist:
        return JsonResponse({'error': 'Audit not found'}, status=404)