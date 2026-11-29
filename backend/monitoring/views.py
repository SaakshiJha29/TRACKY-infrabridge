from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.db.models import Count, Avg
from projects.models import Project
from schedules.models import Activity
from progress.models import ProgressUpdate
from monitoring.services import BridgeCalculationService

class DashboardOverviewView(APIView):
    """
    Summary cards and global analytics aggregated directly from live PostgreSQL database records.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        as_of_date = request.query_params.get('as_of_date')
        projects = Project.objects.all()
        activities = Activity.objects.all()

        total_projects = projects.count()
        total_activities = activities.count()

        # Calculate metrics across all projects
        project_metrics = [BridgeCalculationService.calculate_project_metrics(p, as_of_date) for p in projects]

        active_projects = sum(1 for m in project_metrics if m['status'] in ['IN_PROGRESS', 'PLANNED'])
        completed_projects = sum(1 for m in project_metrics if m['status'] == 'COMPLETED')
        delayed_projects = sum(1 for m in project_metrics if m['status'] == 'DELAYED')

        avg_completion = 0.0
        if project_metrics:
            avg_completion = round(sum(m['actual_progress'] for m in project_metrics) / len(project_metrics), 2)

        # Activity level status counts
        activity_metrics = [BridgeCalculationService.get_activity_bridge_metrics(a, as_of_date) for a in activities]

        status_counts = {
            'ON_TRACK': sum(1 for a in activity_metrics if a['status'] == 'ON_TRACK'),
            'AHEAD': sum(1 for a in activity_metrics if a['status'] == 'AHEAD'),
            'DELAYED': sum(1 for a in activity_metrics if a['status'] == 'DELAYED'),
            'COMPLETED': sum(1 for a in activity_metrics if a['status'] == 'COMPLETED'),
            'NOT_STARTED': sum(1 for a in activity_metrics if a['status'] == 'NOT_STARTED'),
        }

        # Project-wise planned vs actual
        project_progress_chart = [
            {
                'project_id': m['project_id'],
                'project_code': m['project_code'],
                'project_name': m['project_name'],
                'planned_progress': m['planned_progress'],
                'actual_progress': m['actual_progress'],
                'variance': m['variance'],
                'status': m['status']
            }
            for m in project_metrics
        ]

        # Recent updates list
        recent_updates = ProgressUpdate.objects.select_related('activity', 'activity__project', 'submitted_by').order_by('-update_date', '-created_at')[:8]
        recent_updates_data = [
            {
                'id': u.id,
                'activity_code': u.activity.activity_code,
                'activity_name': u.activity.name,
                'project_name': u.activity.project.name,
                'completion_percentage': u.completion_percentage,
                'update_date': str(u.update_date),
                'submitted_by': u.submitted_by.get_full_name() or u.submitted_by.username if u.submitted_by else 'Unknown',
                'review_status': u.review_status,
                'remarks': u.work_completed_description
            }
            for u in recent_updates
        ]

        return Response({
            'summary': {
                'total_projects': total_projects,
                'active_projects': active_projects,
                'completed_projects': completed_projects,
                'delayed_projects': delayed_projects,
                'average_completion': avg_completion,
                'total_activities': total_activities
            },
            'status_distribution': status_counts,
            'project_progress': project_progress_chart,
            'recent_updates': recent_updates_data,
            'as_of_date': str(BridgeCalculationService.parse_date(as_of_date))
        })

class BridgeActivitiesMonitoringView(APIView):
    """
    Searchable, filterable list of all activities with real-time bridge calculations.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        as_of_date = request.query_params.get('as_of_date')
        project_id = request.query_params.get('project')
        status_filter = request.query_params.get('status')
        search = request.query_params.get('search', '').lower()

        activities = Activity.objects.all().select_related('project', 'assigned_to').prefetch_related('progress_updates')
        if project_id:
            activities = activities.filter(project_id=project_id)

        results = []
        for act in activities:
            m = BridgeCalculationService.get_activity_bridge_metrics(act, as_of_date)
            
            # Apply status filter
            if status_filter and m['status'] != status_filter:
                continue

            # Apply search filter
            if search:
                matched = (
                    search in m['activity_name'].lower() or
                    search in m['activity_code'].lower() or
                    search in m['project_name'].lower() or
                    search in m['assigned_to_name'].lower()
                )
                if not matched:
                    continue

            results.append(m)

        # Sort results: delayed first, then critical priority
        results.sort(key=lambda x: (0 if x['status'] == 'DELAYED' else 1, x['variance']))

        return Response({
            'count': len(results),
            'as_of_date': str(BridgeCalculationService.parse_date(as_of_date)),
            'results': results
        })
