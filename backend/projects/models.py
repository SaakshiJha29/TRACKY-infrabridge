from django.db import models
from django.conf import settings

class Project(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'PLANNED', 'Planned'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        COMPLETED = 'COMPLETED', 'Completed'
        DELAYED = 'DELAYED', 'Delayed'

    project_code = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=255)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_projects'
    )
    start_date = models.DateField()
    expected_completion_date = models.DateField()
    actual_completion_date = models.DateField(blank=True, null=True)
    budget = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project_code} - {self.name}"

class ProjectTeam(models.Model):
    class RoleInProject(models.TextChoices):
        LEAD = 'LEAD', 'Project Lead'
        SITE_ENGINEER = 'SITE_ENGINEER', 'Site Engineer'
        QUALITY_INSPECTOR = 'QUALITY_INSPECTOR', 'Quality Inspector'
        SAFETY_OFFICER = 'SAFETY_OFFICER', 'Safety Officer'
        SUPERVISOR = 'SUPERVISOR', 'Field Supervisor'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='team_members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_assignments')
    role_in_project = models.CharField(max_length=50, choices=RoleInProject.choices, default=RoleInProject.SITE_ENGINEER)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('project', 'user')

    def __str__(self):
        return f"{self.user.username} in {self.project.project_code}"
