import csv
import io
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.http import HttpResponse
from projects.models import Project
from schedules.models import Activity
from progress.models import ProgressUpdate
from monitoring.services import BridgeCalculationService

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

class ProjectReportsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        as_of_date = request.query_params.get('as_of_date')
        projects = Project.objects.all()
        data = [BridgeCalculationService.calculate_project_metrics(p, as_of_date) for p in projects]
        return Response({'results': data})

class ExportReportCSVView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        as_of_date = request.query_params.get('as_of_date')
        project_id = request.query_params.get('project')

        activities = Activity.objects.all().select_related('project', 'assigned_to')
        if project_id:
            activities = activities.filter(project_id=project_id)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="progress_variance_report.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Project Code', 'Project Name', 'Activity Code', 'Activity Name',
            'Assigned Member', 'Planned Start', 'Planned End', 'Planned Progress (%)',
            'Actual Progress (%)', 'Variance (%)', 'Status', 'As of Date'
        ])

        for act in activities:
            m = BridgeCalculationService.get_activity_bridge_metrics(act, as_of_date)
            writer.writerow([
                m['project_code'],
                m['project_name'],
                m['activity_code'],
                m['activity_name'],
                m['assigned_to_name'],
                m['planned_start_date'],
                m['planned_end_date'],
                m['planned_progress'],
                m['actual_progress'],
                m['variance'],
                m['status_display'],
                m['as_of_date']
            ])

        return response

class ExportReportPDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        as_of_date = request.query_params.get('as_of_date')
        project_id = request.query_params.get('project')

        activities = Activity.objects.all().select_related('project', 'assigned_to')
        if project_id:
            activities = activities.filter(project_id=project_id)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
        elements = []

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            name='TitleStyle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#172554'),
            spaceAfter=10
        )
        sub_style = ParagraphStyle(
            name='SubStyle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#64748B'),
            spaceAfter=15
        )

        elements.append(Paragraph("Infrastructure Progress & Schedule Variance Report", title_style))
        elements.append(Paragraph(f"Real-Time Planning-to-Execution Bridge Analysis | Generated for Date: {BridgeCalculationService.parse_date(as_of_date)}", sub_style))

        # Table data
        table_data = [[
            'Project', 'Code', 'Activity Name', 'Assigned To', 'Start', 'End', 'Planned %', 'Actual %', 'Variance %', 'Status'
        ]]

        for act in activities:
            m = BridgeCalculationService.get_activity_bridge_metrics(act, as_of_date)
            status_text = m['status_display']
            table_data.append([
                m['project_code'],
                m['activity_code'],
                m['activity_name'][:25] + ('...' if len(m['activity_name']) > 25 else ''),
                m['assigned_to_name'][:18],
                m['planned_start_date'],
                m['planned_end_date'],
                f"{m['planned_progress']}%",
                f"{m['actual_progress']}%",
                f"{m['variance']}%",
                status_text
            ])

        t = Table(table_data, colWidths=[65, 55, 170, 95, 65, 65, 55, 50, 60, 85])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#172554')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ]))

        elements.append(t)
        doc.build(elements)

        buffer.seek(0)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="progress_variance_report.pdf"'
        return response
