# reports/models.py
from django.db import models
from accounts.models import Patient, User

class Report(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("verified", "Verified"),
        ("downloadable", "Downloadable"),
        ("rejected", "Rejected")
    ]
    
    report_id = models.BigAutoField(primary_key=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="reports")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="uploads")
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approvals")
    test_name = models.CharField(max_length=200)
    test_type = models.CharField(max_length=100, blank=True, null=True)  # e.g., Blood, Urine, X-ray
    file = models.FileField(upload_to="reports/%Y/%m/")
    is_critical = models.BooleanField(default=False)
    visibility = models.CharField(max_length=32, default="private")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    comments = models.TextField(blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ["-uploaded_at"]
    
    def __str__(self):
        return f"{self.test_name} - {self.patient} ({self.status})"
