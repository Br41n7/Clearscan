from django.contrib import admin
from .models import Dataset, TrainingJob, ModelCheckpoint, EvaluationResult, TrainingTemplate


class TrainingJobInline(admin.TabularInline):
    model = TrainingJob
    extra = 0
    readonly_fields = ['name', 'status', 'progress', 'created_at']


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by', 'total_images', 'total_annotations', 'is_ready', 'is_active', 'created_at']
    list_filter = ['is_ready', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['total_images', 'total_annotations', 'instrument_types', 'created_at', 'updated_at']
    inlines = [TrainingJobInline]
    
    fieldsets = (
        ('Dataset Information', {
            'fields': ('name', 'description', 'created_by')
        }),
        ('Statistics', {
            'fields': ('total_images', 'total_annotations', 'instrument_types', 'is_ready', 'is_active')
        }),
        ('Files', {
            'fields': ('data_dir', 'config_file')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TrainingJob)
class TrainingJobAdmin(admin.ModelAdmin):
    list_display = ['name', 'model', 'dataset', 'trainer', 'status', 'progress', 'final_accuracy', 'created_at']
    list_filter = ['status', 'created_at', 'trainer', 'model']
    search_fields = ['name', 'description', 'model__name', 'trainer__username', 'dataset__name']
    readonly_fields = ['created_at', 'started_at', 'completed_at', 'training_time']
    
    fieldsets = (
        ('Job Information', {
            'fields': ('name', 'description', 'model', 'dataset', 'trainer')
        }),
        ('Status', {
            'fields': ('status', 'progress')
        }),
        ('Training Parameters', {
            'fields': ('epochs', 'batch_size', 'learning_rate', 'image_size', 'confidence_threshold', 'iou_threshold', 'enable_augmentation', 'augmentation_config')
        }),
        ('Results', {
            'fields': ('final_accuracy', 'final_loss', 'final_map', 'training_time')
        }),
        ('Files and Logs', {
            'fields': ('log_file', 'metrics_file', 'weights_file', 'checkpoints_dir')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ModelCheckpoint)
class ModelCheckpointAdmin(admin.ModelAdmin):
    list_display = ['training_job', 'epoch', 'loss', 'accuracy', 'file_size', 'created_at']
    list_filter = ['training_job', 'created_at']
    search_fields = ['training_job__name', 'notes']
    readonly_fields = ['file_size', 'created_at']
    
    fieldsets = (
        ('Checkpoint Information', {
            'fields': ('training_job', 'epoch', 'is_best')
        }),
        ('Metrics', {
            'fields': ('loss', 'accuracy', 'precision', 'recall', 'f1_score')
        }),
        ('File', {
            'fields': ('checkpoint_file', 'file_size', 'notes')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )


@admin.register(EvaluationResult)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = ['model', 'dataset', 'evaluator', 'map_score', 'accuracy', 'created_at']
    list_filter = ['created_at', 'evaluator', 'model']
    search_fields = ['model__name', 'dataset__name', 'evaluator__username']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Evaluation Information', {
            'fields': ('model', 'dataset', 'evaluator', 'test_images_count')
        }),
        ('Performance Metrics', {
            'fields': ('map_score', 'accuracy', 'precision', 'recall', 'f1_score')
        }),
        ('Detailed Metrics', {
            'fields': ('per_class_metrics', 'confusion_matrix'),
            'classes': ('collapse',)
        }),
        ('Files', {
            'fields': ('report_file', 'visualization_files')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )


@admin.register(TrainingTemplate)
class TrainingTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Template Information', {
            'fields': ('name', 'description', 'created_by', 'is_active')
        }),
        ('Training Parameters', {
            'fields': ('epochs', 'batch_size', 'learning_rate', 'image_size', 'confidence_threshold', 'iou_threshold')
        }),
        ('Data Settings', {
            'fields': ('enable_augmentation', 'augmentation_config')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )