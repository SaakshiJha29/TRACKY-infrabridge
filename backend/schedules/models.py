from django.db import models
from django.conf import settings
from projects.models import Project

class Activity(models.Model):
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    class Status(models.TextChoices):
        NOT_STARTED = 'NOT_STARTED', 'Not Started'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        ON_TRACK = 'ON_TRACK', 'On Track'
        AHEAD = 'AHEAD', 'Ahead of Schedule'
        DELAYED = 'DELAYED', 'Delayed'
        COMPLETED = 'COMPLETED', 'Completed'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='activities')
    activity_code = models.CharField(max_length=50, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    planned_start_date = models.DateField()
    planned_end_date = models.DateField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_activities'
    )
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    weightage = models.FloatField(default=1.0, help_text="Weightage of activity in overall project (0.1 to 10.0)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['planned_start_date', 'id']
        unique_together = ('project', 'activity_code')

    def __str__(self):
        return f"[{self.project.project_code}] {self.activity_code} - {self.name}"

    @property
    def planned_duration_days(self):
        return (self.planned_end_date - self.planned_start_date).days + 1

class ActivityDependency(models.Model):
    class DependencyType(models.TextChoices):
        FINISH_TO_START = 'FS', 'Finish-to-Start'
        START_TO_START = 'SS', 'Start-to-Start'
        FINISH_TO_FINISH = 'FF', 'Finish-to-Finish'
        START_TO_FINISH = 'SF', 'Start-to-Finish'

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='dependencies')
    depends_on = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='dependent_activities')
    dependency_type = models.CharField(max_length=2, choices=DependencyType.choices, default=DependencyType.FINISH_TO_START)
    lag_days = models.IntegerField(default=0)

    class Meta:
        unique_together = ('activity', 'depends_on')

    def __str__(self):
        return f"{self.activity.activity_code} depends on {self.depends_on.activity_code}"

class Milestone(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='milestones')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    target_date = models.DateField()
    achieved_date = models.DateField(blank=True, null=True)
    is_achieved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['target_date']

    def __str__(self):
        return f"{self.project.project_code} - Milestone: {self.name}"
