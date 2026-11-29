from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
from projects.models import Project, ProjectTeam
from projects.serializers import ProjectSerializer, ProjectTeamSerializer
from accounts.permissions import IsManagerOrAdmin, IsAdminUserRole
from monitoring.services import BridgeCalculationService

class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsManagerOrAdmin()]
        elif self.action in ['update', 'partial_update']:
            return [IsManagerOrAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = Project.objects.all()

        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(project_code__icontains=search) |
                Q(location__icontains=search)
            )

        if user.role == 'INSPECTOR':
            assigned_project_ids = ProjectTeam.objects.filter(user=user).values_list('project_id', flat=True)
            managed_project_ids = Project.objects.filter(manager=user).values_list('id', flat=True)
            queryset = queryset.filter(id__in=set(list(assigned_project_ids) + list(managed_project_ids)))

        return queryset

    @action(detail=True, methods=['get'])
    def metrics(self, request, pk=None):
        project = self.get_object()
        as_of_date = request.query_params.get('as_of_date')
        metrics = BridgeCalculationService.calculate_project_metrics(project, as_of_date)
        return Response(metrics)

    @action(detail=True, methods=['post'], permission_classes=[IsManagerOrAdmin])
    def assign_member(self, request, pk=None):
        project = self.get_object()
        user_id = request.data.get('user_id')
        role_in_project = request.data.get('role_in_project', 'SITE_ENGINEER')

        if not user_id:
            return Response({'error': 'user_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        team_member, created = ProjectTeam.objects.get_or_create(
            project=project,
            user_id=user_id,
            defaults={'role_in_project': role_in_project}
        )
        if not created:
            team_member.role_in_project = role_in_project
            team_member.save()

        return Response(ProjectTeamSerializer(team_member).data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], permission_classes=[IsManagerOrAdmin])
    def remove_member(self, request, pk=None):
        project = self.get_object()
        user_id = request.data.get('user_id')
        ProjectTeam.objects.filter(project=project, user_id=user_id).delete()
        return Response({'status': 'Member removed successfully'}, status=status.HTTP_200_OK)

class ProjectTeamViewSet(viewsets.ModelViewSet):
    queryset = ProjectTeam.objects.all()
    serializer_class = ProjectTeamSerializer
    permission_classes = [IsManagerOrAdmin]
