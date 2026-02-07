# reports/views.py
from rest_framework import generics, permissions, status, serializers
import logging

logger = logging.getLogger(__name__)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
from django.db.models import Q
from .models import Report
from .serializers import ReportSerializer, ReportUploadSerializer
from accounts.models import Patient, Doctor, LabTechnician


class UploadReportView(generics.CreateAPIView):
    """Lab technician uploads a report for a patient"""
    serializer_class = ReportUploadSerializer
    queryset = Report.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def perform_create(self, serializer):
        # Verify user is a lab technician
        if self.request.user.role != "lab_technician":
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only lab technicians can upload reports")
        serializer.save()


class MarkReportVerifiedView(APIView):
    """Doctor marks a report as verified/downloadable"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, report_id):
        try:
            report = Report.objects.get(report_id=report_id)
        except Report.DoesNotExist:
            return Response({"error": "Report not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Only doctors can verify
        if request.user.role != "doctor":
            return Response(
                {"error": "Only doctors can verify reports"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if report.status == "downloadable":
            return Response(
                {"error": "Report already verified"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        report.status = "downloadable"
        report.verified_at = timezone.now()
        report.approved_by = request.user
        report.save()
        
        serializer = ReportSerializer(report)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PatientReportsListView(generics.ListAPIView):
    """List reports visible to the current user"""
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        
        # Patient sees only their own reports
        if user.role == "patient":
            try:
                patient = Patient.objects.get(user=user)
                return Report.objects.filter(patient=patient).order_by("-uploaded_at")
            except Patient.DoesNotExist:
                return Report.objects.none()
        
        # Doctor sees all verified/downloadable reports (or all based on requirements)
        if user.role == "doctor":
            return Report.objects.all().order_by("-uploaded_at")
        
        # Lab technician sees all reports they uploaded
        if user.role == "lab_technician":
            return Report.objects.filter(uploaded_by=user).order_by("-uploaded_at")
        
        # Admin sees all reports
        if user.role == "admin":
            return Report.objects.all().order_by("-uploaded_at")
        
        return Report.objects.none()

    def list(self, request, *args, **kwargs):
        """Override list to add debug logging of requester and result count"""
        user = request.user
        try:
            qs = self.get_queryset()
            count = qs.count() if qs is not None else 0
        except Exception as e:
            logger.exception('Error building queryset for user %s: %s', getattr(user, 'username', None), e)
            return Response({'detail': 'Error fetching reports'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        # Ensure visibility in console logs for easier debugging
        info_msg = f"PatientReportsListView called by user={getattr(user, 'username', None)} role={getattr(user, 'role', None)} returning_count={count}"
        logger.info(info_msg)
        print(info_msg)
        logger.debug('PatientReportsListView (debug) returning_count=%s', count)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


class DoctorReportListView(generics.ListAPIView):
    """Doctor dashboard - list all reports with patient info"""
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.role != "doctor":
            return Report.objects.none()
        return Report.objects.all().prefetch_related('patient', 'uploaded_by').order_by("-uploaded_at")


class LabAssistantReportsView(generics.ListAPIView):
    """Lab assistant dashboard - list reports they uploaded"""
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.role != "lab_technician":
            return Report.objects.none()
        return Report.objects.filter(uploaded_by=self.request.user).order_by("-uploaded_at")
