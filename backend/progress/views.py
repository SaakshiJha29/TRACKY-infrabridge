from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.utils import timezone
from progress.models import ProgressUpdate, Notification
from progress.serializers import ProgressUpdateSerializer, NotificationSerializer
from accounts.permissions import IsManagerOrAdmin, IsInspectorOrAbove

class ProgressUpdateViewSet(viewsets.ModelViewSet):
    queryset = ProgressUpdate.objects.all()
    serializer_class = ProgressUpdateSerializer
    permission_classes = [IsInspectorOrAbove]

    def get_queryset(self):
        queryset = ProgressUpdate.objects.all().select_related('activity', 'activity__project', 'submitted_by', 'reviewed_by')
        activity_id = self.request.query_params.get('activity')
        if activity_id:
            queryset = queryset.filter(activity_id=activity_id)

        project_id = self.request.query_params.get('project')
        if project_id:
            queryset = queryset.filter(activity__project_id=project_id)

        review_status = self.request.query_params.get('review_status')
        if review_status:
            queryset = queryset.filter(review_status=review_status)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        # Automatically set submitted_by and default review status
        # If user is manager or admin, auto-approved; if inspector, defaults to approved or pending based on system setting
        serializer.save(
            submitted_by=user,
            review_status='APPROVED'  # Auto-accept progress update to immediately bridge to planning
        )

    @action(detail=True, methods=['post'], permission_classes=[IsManagerOrAdmin])
    def review(self, request, pk=None):
        update = self.get_object()
        review_status = request.data.get('review_status')
        review_remarks = request.data.get('review_remarks', '')

        if review_status not in ['APPROVED', 'REJECTED']:
            return Response({'error': 'review_status must be APPROVED or REJECTED'}, status=status.HTTP_400_BAD_REQUEST)

        update.review_status = review_status
        update.review_remarks = review_remarks
        update.reviewed_by = request.user
        update.reviewed_at = timezone.now()
        update.save()

        return Response(ProgressUpdateSerializer(update).data)

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save()
        return Response({'status': 'marked as read'})
