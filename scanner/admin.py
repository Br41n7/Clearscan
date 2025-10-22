from django.contrib import admin
from .models import ScanResult, Detection, AIModel, Annotation, BoundingBox, TrainingSession


class DetectionInline(admin.TabularInline):
    model = Detection
    extra = 0
    readonly_fields = ['instrument_type', 'confidence_score', 'area', 'center_x', 'center_y']


@admin.register(ScanResult)
class ScanResultAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'detection_count', 'confidence_threshold', 'processing_time', 'created_at']
    list_filter = ['status', 'created_at', 'confidence_threshold']
    search_fields = ['user__username', 'id']
    readonly_fields = ['detection_count', 'processing_time', 'image_width', 'image_height', 'file_size', 'created_at', 'updated_at']
    inlines = [DetectionInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'original_image', 'processed_image', 'status')
        }),
        ('Detection Settings', {
            'fields': ('confidence_threshold',)
        }),
        ('Results', {
            'fields': ('detection_count', 'processing_time')
        }),
        ('Image Information', {
            'fields': ('image_width', 'image_height', 'file_size'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Detection)
class DetectionAdmin(admin.ModelAdmin):
    list_display = ['scan_result', 'instrument_type', 'confidence_score', 'area', 'created_at']
    list_filter = ['instrument_type', 'created_at', 'scan_result__status']
    search_fields = ['scan_result__id', 'instrument_type']
    readonly_fields = ['scan_result', 'instrument_type', 'confidence_score', 'bounding_box', 'area', 'center_x', 'center_y']
    
    def has_add_permission(self, request):
        return False


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = ['name', 'version', 'is_active', 'accuracy', 'precision', 'recall', 'created_by', 'created_at']
    list_filter = ['is_active', 'created_at', 'training_date']
    search_fields = ['name', 'version', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Model Information', {
            'fields': ('name', 'version', 'description', 'is_active')
        }),
        ('Files', {
            'fields': ('model_file', 'config_file')
        }),
        ('Performance Metrics', {
            'fields': ('accuracy', 'precision', 'recall', 'f1_score', 'training_date')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class BoundingBoxInline(admin.TabularInline):
    model = BoundingBox
    extra = 0


@admin.register(Annotation)
class AnnotationAdmin(admin.ModelAdmin):
    list_display = ['id', 'scan_result', 'annotator', 'is_verified', 'verified_by', 'created_at']
    list_filter = ['is_verified', 'created_at']
    search_fields = ['scan_result__id', 'annotator__username', 'notes']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [BoundingBoxInline]
    
    fieldsets = (
        ('Annotation Information', {
            'fields': ('image', 'scan_result', 'annotator', 'is_verified', 'verified_by')
        }),
        ('Details', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(BoundingBox)
class BoundingBoxAdmin(admin.ModelAdmin):
    list_display = ['annotation', 'instrument_type', 'x', 'y', 'width', 'height', 'is_difficult', 'is_truncated']
    list_filter = ['instrument_type', 'is_difficult', 'is_truncated']
    search_fields = ['annotation__id', 'instrument_type']


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'model', 'trainer', 'status', 'progress', 'final_accuracy', 'created_at']
    list_filter = ['status', 'created_at', 'trainer']
    search_fields = ['name', 'model__name', 'trainer__username']
    readonly_fields = ['created_at', 'started_at', 'completed_at', 'training_time']
    
    fieldsets = (
        ('Session Information', {
            'fields': ('name', 'model', 'trainer', 'description')
        }),
        ('Status', {
            'fields': ('status', 'progress')
        }),
        ('Training Parameters', {
            'fields': ('epochs', 'batch_size', 'learning_rate', 'image_size', 'confidence_threshold', 'iou_threshold')
        }),
        ('Results', {
            'fields': ('final_accuracy', 'final_loss', 'final_map', 'training_time')
        }),
        ('Files', {
            'fields': ('log_file', 'metrics_file', 'weights_file', 'checkpoints_dir')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )