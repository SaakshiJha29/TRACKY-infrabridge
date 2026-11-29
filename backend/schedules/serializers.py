from rest_framework import serializers
from schedules.models import Activity, ActivityDependency, Milestone
from accounts.serializers import UserSerializer
from monitoring.services import BridgeCalculationService

class ActivityDependencySerializer(serializers.ModelSerializer):
    depends_on_code = serializers.CharField(source='depends_on.activity_code', read_only=True)
    depends_on_name = serializers.CharField(source='depends_on.name', read_only=True)

    class Meta:
        model = ActivityDependency
        fields = ['id', 'activity', 'depends_on', 'depends_on_code', 'depends_on_name', 'dependency_type', 'lag_days']

class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = ['id', 'project', 'name', 'description', 'target_date', 'achieved_date', 'is_achieved', 'created_at']
        read_only_fields = ['id', 'created_at']

class ActivitySerializer(serializers.ModelSerializer):
    assigned_to_details = UserSerializer(source='assigned_to', read_only=True)
    dependencies = ActivityDependencySerializer(many=True, read_only=True)
    planned_duration_days = serializers.ReadOnlyField()
    metrics = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'project', 'activity_code', 'name', 'description',
            'planned_start_date', 'planned_end_date', 'planned_duration_days',
            'assigned_to', 'assigned_to_details', 'priority', 'weightage',
            'dependencies', 'metrics', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_metrics(self, obj):
        # Extract optional query param as_of_date if in request context
        request = self.context.get('request')
        as_of_date = None
        if request and 'as_of_date' in request.query_params:
            as_of_date = request.query_params.get('as_of_date')
        return BridgeCalculationService.get_activity_bridge_metrics(obj, as_of_date)
