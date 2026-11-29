from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
from schedules.models import Activity, ActivityDependency, Milestone
from schedules.serializers import ActivitySerializer, ActivityDependencySerializer, MilestoneSerializer
from accounts.permissions import IsManagerOrAdmin
from monitoring.services import BridgeCalculationService

class ActivityViewSet(viewsets.ModelViewSet):
    queryset = Activity.objects.all()
    serializer_class = ActivitySerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManagerOrAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        queryset = Activity.objects.all().select_related('project', 'assigned_to').prefetch_related('dependencies')
        project_id = self.request.query_params.get('project')
        if project_id:
            queryset = queryset.filter(project_id=project_id)

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(activity_code__icontains=search)
            )

        assigned_to = self.request.query_params.get('assigned_to')
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)

        return queryset

    @action(detail=True, methods=['get'])
    def bridge_metrics(self, request, pk=None):
        activity = self.get_object()
        as_of_date = request.query_params.get('as_of_date')
        metrics = BridgeCalculationService.get_activity_bridge_metrics(activity, as_of_date)
        return Response(metrics)

class ActivityDependencyViewSet(viewsets.ModelViewSet):
    queryset = ActivityDependency.objects.all()
    serializer_class = ActivityDependencySerializer
    permission_classes = [IsManagerOrAdmin]

class MilestoneViewSet(viewsets.ModelViewSet):
    queryset = Milestone.objects.all()
    serializer_class = MilestoneSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManagerOrAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        queryset = Milestone.objects.all()
        project_id = self.request.query_params.get('project')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        return queryset
