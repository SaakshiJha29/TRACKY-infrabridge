from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from schedules.models import Activity

class ProgressUpdate(models.Model):
    class ReviewStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='progress_updates')
    update_date = models.DateField(db_index=True)
    completion_percentage = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text="Percentage of completion (0 to 100)"
    )
    work_completed_description = models.TextField()
    issues_encountered = models.TextField(blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to='progress_photos/%Y/%m/', blank=True, null=True)
    photo_url = models.URLField(blank=True, null=True, help_text="Direct link if image is externally hosted or stored as URL")
    
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='submitted_updates'
    )
    review_status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.APPROVED
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_updates'
    )
    review_remarks = models.TextField(blank=True, null=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-update_date', '-created_at']

    def __str__(self):
        return f"{self.activity.activity_code} - {self.completion_percentage}% on {self.update_date}"

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"
