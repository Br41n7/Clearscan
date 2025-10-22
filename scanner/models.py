from django.db import models
from django.contrib.auth import get_user_model
import json

User = get_user_model()


class ScanResult(models.Model):
    """Model to store scan results"""
    
    SCAN_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scans')
    original_image = models.ImageField(upload_to='scans/original/')
    processed_image = models.ImageField(upload_to='scans/processed/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=SCAN_STATUS, default='pending')
    confidence_threshold = models.FloatField(default=0.5)
    detection_count = models.IntegerField(default=0)
    processing_time = models.FloatField(blank=True, null=True)  # in seconds
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Metadata
    image_width = models.IntegerField(blank=True, null=True)
    image_height = models.IntegerField(blank=True, null=True)
    file_size = models.IntegerField(blank=True, null=True)  # in bytes
    
    def __str__(self):
        return f"Scan {self.id} by {self.user.username} - {self.status}"
    
    class Meta:
        ordering = ['-created_at']


class Detection(models.Model):
    """Model to store individual detection results"""
    
    INSTRUMENT_TYPES = (
        ('scalpel', 'Scalpel'),
        ('forceps', 'Forceps'),
        ('scissors', 'Scissors'),
        ('retractor', 'Retractor'),
        ('needle_holder', 'Needle Holder'),
        ('suction', 'Suction Device'),
        ('clamp', 'Clamp'),
        ('other', 'Other'),
    )
    
    scan_result = models.ForeignKey(ScanResult, on_delete=models.CASCADE, related_name='detections')
    instrument_type = models.CharField(max_length=50, choices=INSTRUMENT_TYPES)
    confidence_score = models.FloatField()
    bounding_box = models.JSONField()  # {'x': int, 'y': int, 'width': int, 'height': int}
    area = models.FloatField(blank=True, null=True)  # in pixels
    center_x = models.FloatField(blank=True, null=True)
    center_y = models.FloatField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        """Calculate area and center coordinates"""
        if self.bounding_box:
            x, y, w, h = self.bounding_box['x'], self.bounding_box['y'], self.bounding_box['width'], self.bounding_box['height']
            self.area = w * h
            self.center_x = x + w / 2
            self.center_y = y + h / 2
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.instrument_type} ({self.confidence_score:.2f})"


class AIModel(models.Model):
    """Model to store AI model information"""
    
    name = models.CharField(max_length=100)
    version = models.CharField(max_length=20)
    model_file = models.FileField(upload_to='models/')
    config_file = models.FileField(upload_to='models/config/', blank=True, null=True)
    is_active = models.BooleanField(default=False)
    accuracy = models.FloatField(blank=True, null=True)
    precision = models.FloatField(blank=True, null=True)
    recall = models.FloatField(blank=True, null=True)
    f1_score = models.FloatField(blank=True, null=True)
    training_date = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} v{self.version}"


class TrainingSession(models.Model):
    """Model to track training sessions"""
    
    STATUS_CHOICES = (
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    )
    
    name = models.CharField(max_length=200)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='training_sessions')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    
    # Training parameters
    epochs = models.IntegerField(default=100)
    batch_size = models.IntegerField(default=16)
    learning_rate = models.FloatField(default=0.001)
    image_size = models.IntegerField(default=640)
    
    # Results
    final_accuracy = models.FloatField(blank=True, null=True)
    final_loss = models.FloatField(blank=True, null=True)
    training_time = models.FloatField(blank=True, null=True)  # in minutes
    
    # Logs and files
    training_log = models.TextField(blank=True)
    metrics_file = models.FileField(upload_to='training/metrics/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"Training: {self.name} - {self.status}"


class Annotation(models.Model):
    """Model for storing image annotations"""
    
    image = models.ImageField(upload_to='annotations/images/')
    scan_result = models.ForeignKey(ScanResult, on_delete=models.CASCADE, related_name='annotations', blank=True, null=True)
    annotator = models.ForeignKey(User, on_delete=models.CASCADE)
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_annotations')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Annotation {self.id} by {self.annotator.username}"


class BoundingBox(models.Model):
    """Model for bounding box annotations"""
    
    annotation = models.ForeignKey(Annotation, on_delete=models.CASCADE, related_name='bounding_boxes')
    instrument_type = models.CharField(max_length=50, choices=Detection.INSTRUMENT_TYPES)
    x = models.IntegerField()
    y = models.IntegerField()
    width = models.IntegerField()
    height = models.IntegerField()
    is_difficult = models.BooleanField(default=False)
    is_truncated = models.BooleanField(default=False)
    
    def to_dict(self):
        return {
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height
        }
    
    def __str__(self):
        return f"Box: {self.instrument_type} at ({self.x}, {self.y})"