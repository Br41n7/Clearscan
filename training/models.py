from django.db import models
from django.contrib.auth import get_user_model
import json
import os

User = get_user_model()


class Dataset(models.Model):
    """Model for training datasets"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Dataset statistics
    total_images = models.IntegerField(default=0)
    total_annotations = models.IntegerField(default=0)
    instrument_types = models.JSONField(default=list)
    
    # Files and directories
    data_dir = models.CharField(max_length=500)
    config_file = models.FileField(upload_to='datasets/config/', blank=True, null=True)
    
    # Status
    is_ready = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.total_images} images)"
    
    def update_statistics(self):
        """Update dataset statistics"""
        try:
            from .utils import calculate_dataset_stats
            stats = calculate_dataset_stats(self.data_dir)
            
            self.total_images = stats.get('total_images', 0)
            self.total_annotations = stats.get('total_annotations', 0)
            self.instrument_types = stats.get('instrument_types', [])
            self.is_ready = self.total_images > 0 and self.total_annotations > 0
            
            self.save()
        except Exception as e:
            import logging
            logger = logging.getLogger('clearscan')
            logger.error(f"Error updating dataset statistics: {str(e)}")


class TrainingJob(models.Model):
    """Model for training jobs"""
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('paused', 'Paused'),
    )
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Foreign keys
    model = models.ForeignKey('scanner.AIModel', on_delete=models.CASCADE, related_name='training_jobs')
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='training_jobs')
    trainer = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Training parameters
    epochs = models.IntegerField(default=100)
    batch_size = models.IntegerField(default=16)
    learning_rate = models.FloatField(default=0.001)
    image_size = models.IntegerField(default=640)
    confidence_threshold = models.FloatField(default=0.5)
    iou_threshold = models.FloatField(default=0.45)
    
    # Data augmentation
    enable_augmentation = models.BooleanField(default=True)
    augmentation_config = models.JSONField(default=dict)
    
    # Status and progress
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress = models.FloatField(default=0.0)  # 0-100
    
    # Results
    final_accuracy = models.FloatField(blank=True, null=True)
    final_loss = models.FloatField(blank=True, null=True)
    final_map = models.FloatField(blank=True, null=True)  # Mean Average Precision
    training_time = models.FloatField(blank=True, null=True)  # in minutes
    
    # Files and logs
    log_file = models.FileField(upload_to='training/logs/', blank=True, null=True)
    metrics_file = models.FileField(upload_to='training/metrics/', blank=True, null=True)
    weights_file = models.FileField(upload_to='training/weights/', blank=True, null=True)
    checkpoints_dir = models.CharField(max_length=500, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Training Job: {self.name} - {self.status}"
    
    class Meta:
        ordering = ['-created_at']
    
    def start_training(self):
        """Start the training process"""
        self.status = 'running'
        self.started_at = models.timezone.now()
        self.progress = 0.0
        self.save()
        
        from .tasks import run_training_job
        run_training_job.delay(self.id)
    
    def update_progress(self, progress, message=""):
        """Update training progress"""
        self.progress = max(0, min(100, progress))
        self.last_updated = models.timezone.now()
        
        # Update log file with message
        if message:
            self.append_log(message)
        
        self.save()
    
    def append_log(self, message):
        """Append message to log file"""
        import os
        from django.conf import settings
        from django.core.files.base import ContentFile
        
        timestamp = models.timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {message}\n"
        
        if self.log_file:
            # Read existing log content
            existing_log = ""
            if self.log_file and os.path.exists(self.log_file.path):
                with open(self.log_file.path, 'r') as f:
                    existing_log = f.read()
            
            # Append new entry
            updated_log = existing_log + log_entry
            
            # Save updated log
            self.log_file.delete(save=False)
            self.log_file.save(f"job_{self.id}_log.txt", ContentFile(updated_log.encode()))
        else:
            # Create new log file
            self.log_file.save(f"job_{self.id}_log.txt", ContentFile(log_entry.encode()))
    
    def complete_training(self, results=None):
        """Mark training as completed"""
        self.status = 'completed'
        self.completed_at = models.timezone.now()
        self.progress = 100.0
        
        if results:
            self.final_accuracy = results.get('accuracy')
            self.final_loss = results.get('loss')
            self.final_map = results.get('map')
            
        # Calculate training time
        if self.started_at and self.completed_at:
            duration = self.completed_at - self.started_at
            self.training_time = duration.total_seconds() / 60  # Convert to minutes
        
        self.save()
    
    def fail_training(self, error_message):
        """Mark training as failed"""
        self.status = 'failed'
        self.completed_at = models.timezone.now()
        self.append_log(f"TRAINING FAILED: {error_message}")
        self.save()


class ModelCheckpoint(models.Model):
    """Model for storing training checkpoints"""
    
    training_job = models.ForeignKey(TrainingJob, on_delete=models.CASCADE, related_name='checkpoints')
    epoch = models.IntegerField()
    accuracy = models.FloatField(blank=True, null=True)
    loss = models.FloatField(blank=True, null=True)
    map_score = models.FloatField(blank=True, null=True)
    
    # Checkpoint file
    weights_file = models.FileField(upload_to='training/checkpoints/')
    config_file = models.FileField(upload_to='training/checkpoints/', blank=True, null=True)
    
    # Metadata
    file_size = models.IntegerField(blank=True, null=True)
    is_best = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Checkpoint: Epoch {self.epoch} - {self.training_job.name}"
    
    class Meta:
        ordering = ['-epoch']


class EvaluationResult(models.Model):
    """Model for storing model evaluation results"""
    
    model = models.ForeignKey('scanner.AIModel', on_delete=models.CASCADE, related_name='evaluations')
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='evaluations')
    evaluator = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Evaluation metrics
    precision = models.FloatField()
    recall = models.FloatField()
    f1_score = models.FloatField()
    map_50 = models.FloatField()  # mAP at IoU=0.5
    map_50_95 = models.FloatField()  # mAP at IoU=0.5:0.95
    
    # Per-class metrics
    per_class_metrics = models.JSONField(default=dict)
    
    # Confusion matrix
    confusion_matrix = models.JSONField(default=list)
    
    # Test dataset info
    test_images_count = models.IntegerField()
    test_detections_count = models.IntegerField()
    
    # Evaluation parameters
    confidence_threshold = models.FloatField(default=0.5)
    iou_threshold = models.FloatField(default=0.45)
    
    # Results and files
    evaluation_log = models.TextField(blank=True)
    results_file = models.FileField(upload_to='evaluations/results/', blank=True, null=True)
    visualization_file = models.FileField(upload_to='evaluations/viz/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Evaluation: {self.model.name} on {self.dataset.name}"


class TrainingSchedule(models.Model):
    """Model for scheduled training jobs"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Schedule configuration
    schedule_type = models.CharField(
        max_length=20,
        choices=[
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
            ('interval', 'Interval'),
        ]
    )
    schedule_interval = models.IntegerField(default=1)  # e.g., every 1 day, every 2 weeks
    schedule_time = models.TimeField()  # Time of day to run
    
    # Training configuration (template)
    model_template = models.ForeignKey('scanner.AIModel', on_delete=models.CASCADE, related_name='schedules')
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE)
    trainer = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Training parameters (defaults)
    default_epochs = models.IntegerField(default=100)
    default_batch_size = models.IntegerField(default=16)
    default_learning_rate = models.FloatField(default=0.001)
    
    # Status
    is_active = models.BooleanField(default=True)
    last_run = models.DateTimeField(blank=True, null=True)
    next_run = models.DateTimeField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Schedule: {self.name} ({self.get_schedule_type_display()})"
    
    def calculate_next_run(self):
        """Calculate next run time"""
        from datetime import datetime, timedelta
        
        if not self.is_active:
            self.next_run = None
            self.save()
            return
        
        base_time = self.last_run or models.timezone.now()
        
        if self.schedule_type == 'daily':
            next_time = base_time + timedelta(days=self.schedule_interval)
        elif self.schedule_type == 'weekly':
            next_time = base_time + timedelta(weeks=self.schedule_interval)
        elif self.schedule_type == 'monthly':
            next_time = base_time + timedelta(days=30 * self.schedule_interval)
        else:  # interval
            next_time = base_time + timedelta(days=self.schedule_interval)
        
        # Set the time part
        next_time = next_time.replace(
            hour=self.schedule_time.hour,
            minute=self.schedule_time.minute,
            second=self.schedule_time.second
        )
        
        self.next_run = next_time
        self.save()


class TrainingTemplate(models.Model):
    """Model for reusable training configuration templates"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Training parameters
    epochs = models.IntegerField(default=100)
    batch_size = models.IntegerField(default=16)
    learning_rate = models.FloatField(default=0.001)
    image_size = models.IntegerField(default=640)
    confidence_threshold = models.FloatField(default=0.5)
    iou_threshold = models.FloatField(default=0.45)
    
    # Data augmentation
    enable_augmentation = models.BooleanField(default=True)
    augmentation_config = models.JSONField(default=dict)
    
    # Model architecture settings
    backbone = models.CharField(max_length=50, default='yolov5s')
    pretrained = models.BooleanField(default=True)
    freeze_backbone = models.BooleanField(default=False)
    
    # Optimizer settings
    optimizer = models.CharField(max_length=20, default='Adam')
    weight_decay = models.FloatField(default=0.0005)
    momentum = models.FloatField(default=0.9, blank=True, null=True)
    
    # Learning rate scheduler
    lr_scheduler = models.CharField(max_length=20, default='cosine')
    warmup_epochs = models.IntegerField(default=3)
    
    # Validation settings
    validation_split = models.FloatField(default=0.2)
    save_best_only = models.BooleanField(default=True)
    early_stopping_patience = models.IntegerField(default=10)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Template: {self.name}"