from rest_framework import serializers
from projects.models import Project, ProjectTeam
from accounts.serializers import UserSerializer
from monitoring.services import BridgeCalculationService

class ProjectTeamSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)

    class Meta:
        model = ProjectTeam
        fields = ['id', 'project', 'user', 'user_details', 'role_in_project', 'assigned_at']
        read_only_fields = ['id', 'assigned_at']

class ProjectSerializer(serializers.ModelSerializer):
    manager_details = UserSerializer(source='manager', read_only=True)
    team_members = ProjectTeamSerializer(many=True, read_only=True)
    metrics = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id', 'project_code', 'name', 'description', 'location',
            'manager', 'manager_details', 'start_date', 'expected_completion_date',
            'actual_completion_date', 'budget', 'status', 'created_at', 'updated_at',
            'team_members', 'metrics'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_metrics(self, obj):
        return BridgeCalculationService.calculate_project_metrics(obj)
