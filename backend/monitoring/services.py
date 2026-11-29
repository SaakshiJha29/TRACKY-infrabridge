import os
from datetime import date, datetime
from decimal import Decimal
from django.utils import timezone
from django.db.models import Max

class BridgeCalculationService:
    """
    Central business logic layer for the Planning-to-Execution Bridge.
    Calculates:
      1. Planned progress as of a reference date (linear interpolation).
      2. Actual progress from verified/latest progress updates.
      3. Progress variance = Actual Progress - Planned Progress.
      4. Schedule delay status (Completed, Ahead, On Track, Delayed, Not Started).
    """

    TOLERANCE_PERCENT = 5.0  # Allowable variance (+/- 5%) before labeling Ahead/Delayed

    @classmethod
    def parse_date(cls, ref_date):
        if not ref_date:
            return timezone.now().date()
        if isinstance(ref_date, (datetime,)):
            return ref_date.date()
        if isinstance(ref_date, date):
            return ref_date
        if isinstance(ref_date, str):
            try:
                return datetime.strptime(ref_date, '%Y-%m-%d').date()
            except ValueError:
                return timezone.now().date()
        return timezone.now().date()

    @classmethod
    def calculate_activity_planned_progress(cls, activity, as_of_date=None):
        """
        Calculates expected progress (%) linearly between planned_start_date and planned_end_date.
        """
        as_of = cls.parse_date(as_of_date)
        start = activity.planned_start_date
        end = activity.planned_end_date

        if as_of < start:
            return 0.0
        if as_of >= end:
            return 100.0

        total_days = (end - start).days
        if total_days <= 0:
            return 100.0

        elapsed_days = (as_of - start).days
        planned = (elapsed_days / total_days) * 100.0
        return round(min(max(planned, 0.0), 100.0), 2)

    @classmethod
    def calculate_activity_actual_progress(cls, activity, as_of_date=None):
        """
        Retrieves the latest accepted progress update on or before the given date.
        """
        as_of = cls.parse_date(as_of_date)
        # Filter for approved updates up to as_of date
        latest_update = activity.progress_updates.filter(
            review_status='APPROVED',
            update_date__lte=as_of
        ).order_by('-update_date', '-id').first()

        if latest_update:
            return round(latest_update.completion_percentage, 2), latest_update
        return 0.0, None

    @classmethod
    def evaluate_activity_status(cls, planned_progress, actual_progress, activity, as_of_date=None):
        """
        Evaluates real-time delay status based on progress variance and dates.
        """
        as_of = cls.parse_date(as_of_date)

        if actual_progress >= 100.0:
            return 'COMPLETED', 'Completed'

        variance = actual_progress - planned_progress

        if as_of < activity.planned_start_date and actual_progress == 0.0:
            return 'NOT_STARTED', 'Not Started'

        if variance >= cls.TOLERANCE_PERCENT:
            return 'AHEAD', 'Ahead of Schedule'
        elif variance <= -cls.TOLERANCE_PERCENT:
            return 'DELAYED', 'Delayed'
        else:
            return 'ON_TRACK', 'On Track'

    @classmethod
    def get_activity_bridge_metrics(cls, activity, as_of_date=None):
        """
        Full bridge metrics package for a single activity.
        """
        as_of = cls.parse_date(as_of_date)
        planned = cls.calculate_activity_planned_progress(activity, as_of)
        actual, latest_update = cls.calculate_activity_actual_progress(activity, as_of)
        variance = round(actual - planned, 2)
        status_code, status_label = cls.evaluate_activity_status(planned, actual, activity, as_of)

        return {
            'activity_id': activity.id,
            'activity_code': activity.activity_code,
            'activity_name': activity.name,
            'project_id': activity.project_id,
            'project_code': activity.project.project_code,
            'project_name': activity.project.name,
            'assigned_to_name': activity.assigned_to.get_full_name() or activity.assigned_to.username if activity.assigned_to else 'Unassigned',
            'planned_start_date': str(activity.planned_start_date),
            'planned_end_date': str(activity.planned_end_date),
            'planned_duration_days': activity.planned_duration_days,
            'as_of_date': str(as_of),
            'planned_progress': planned,
            'actual_progress': actual,
            'variance': variance,
            'status': status_code,
            'status_display': status_label,
            'priority': activity.priority,
            'weightage': activity.weightage,
            'latest_update_id': latest_update.id if latest_update else None,
            'latest_update_date': str(latest_update.update_date) if latest_update else None,
            'latest_remarks': latest_update.work_completed_description if latest_update else None
        }

    @classmethod
    def calculate_project_metrics(cls, project, as_of_date=None):
        """
        Calculates aggregate project metrics (weighted by activity weightage or equal).
        """
        as_of = cls.parse_date(as_of_date)
        activities = project.activities.all()

        total_activities = activities.count()
        if total_activities == 0:
            return {
                'project_id': project.id,
                'project_code': project.project_code,
                'project_name': project.name,
                'planned_progress': 0.0,
                'actual_progress': 0.0,
                'variance': 0.0,
                'status': project.status,
                'total_activities': 0,
                'completed_activities': 0,
                'delayed_activities': 0,
                'on_track_activities': 0,
                'ahead_activities': 0,
            }

        total_weight = sum([act.weightage for act in activities]) or 1.0
        weighted_planned = 0.0
        weighted_actual = 0.0

        status_counts = {
            'COMPLETED': 0,
            'DELAYED': 0,
            'ON_TRACK': 0,
            'AHEAD': 0,
            'NOT_STARTED': 0
        }

        for act in activities:
            m = cls.get_activity_bridge_metrics(act, as_of)
            w = act.weightage
            weighted_planned += (m['planned_progress'] * w)
            weighted_actual += (m['actual_progress'] * w)
            status_key = m['status']
            if status_key in status_counts:
                status_counts[status_key] += 1

        overall_planned = round(weighted_planned / total_weight, 2)
        overall_actual = round(weighted_actual / total_weight, 2)
        variance = round(overall_actual - overall_planned, 2)

        if overall_actual >= 100.0:
            proj_status = 'COMPLETED'
        elif status_counts['DELAYED'] > 0 and variance <= -cls.TOLERANCE_PERCENT:
            proj_status = 'DELAYED'
        elif overall_actual > 0:
            proj_status = 'IN_PROGRESS'
        else:
            proj_status = 'PLANNED'

        return {
            'project_id': project.id,
            'project_code': project.project_code,
            'project_name': project.name,
            'planned_progress': overall_planned,
            'actual_progress': overall_actual,
            'variance': variance,
            'status': proj_status,
            'total_activities': total_activities,
            'completed_activities': status_counts['COMPLETED'],
            'delayed_activities': status_counts['DELAYED'],
            'on_track_activities': status_counts['ON_TRACK'],
            'ahead_activities': status_counts['AHEAD'],
            'not_started_activities': status_counts['NOT_STARTED'],
        }
