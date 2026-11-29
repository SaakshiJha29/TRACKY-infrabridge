from rest_framework import serializers
from progress.models import ProgressUpdate, Notification
from accounts.serializers import UserSerializer
from schedules.models import Activity

class ProgressUpdateSerializer(serializers.ModelSerializer):
    submitted_by_details = UserSerializer(source='submitted_by', read_only=True)
    reviewed_by_details = UserSerializer(source='reviewed_by', read_only=True)
    activity_code = serializers.CharField(source='activity.activity_code', read_only=True)
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    project_code = serializers.CharField(source='activity.project.project_code', read_only=True)
    project_name = serializers.CharField(source='activity.project.name', read_only=True)

    class Meta:
        model = ProgressUpdate
        fields = [
            'id', 'activity', 'activity_code', 'activity_name', 'project_code', 'project_name',
            'update_date', 'completion_percentage', 'work_completed_description',
            'issues_encountered', 'remarks', 'photo', 'photo_url',
            'submitted_by', 'submitted_by_details', 'review_status',
            'reviewed_by', 'reviewed_by_details', 'review_remarks', 'reviewed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'reviewed_at', 'reviewed_by']

    def validate_completion_percentage(self, value):
        if value < 0.0 or value > 100.0:
            raise serializers.ValidationError("Completion percentage must be between 0.0 and 100.0%.")
        return value

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'user', 'title', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at']
