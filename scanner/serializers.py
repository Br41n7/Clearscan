from rest_framework import serializers
from .models import ScanResult, Detection, AIModel, Annotation, BoundingBox, TrainingSession


class DetectionSerializer(serializers.ModelSerializer):
    """Serializer for Detection model"""
    
    class Meta:
        model = Detection
        fields = [
            'id', 'instrument_type', 'confidence_score', 'bounding_box',
            'area', 'center_x', 'center_y'
        ]
        read_only_fields = ['area', 'center_x', 'center_y']


class ScanResultSerializer(serializers.ModelSerializer):
    """Serializer for ScanResult model"""
    detections = DetectionSerializer(many=True, read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ScanResult
        fields = [
            'id', 'user', 'user_username', 'original_image', 'processed_image',
            'status', 'confidence_threshold', 'detection_count', 'processing_time',
            'image_width', 'image_height', 'file_size', 'created_at', 'updated_at',
            'detections'
        ]
        read_only_fields = [
            'user', 'detection_count', 'processing_time', 
            'image_width', 'image_height', 'file_size'
        ]


class BoundingBoxSerializer(serializers.ModelSerializer):
    """Serializer for BoundingBox model"""
    
    class Meta:
        model = BoundingBox
        fields = [
            'id', 'instrument_type', 'x', 'y', 'width', 'height',
            'is_difficult', 'is_truncated'
        ]


class AnnotationSerializer(serializers.ModelSerializer):
    """Serializer for Annotation model"""
    bounding_boxes = BoundingBoxSerializer(many=True, read_only=True)
    annotator_username = serializers.CharField(source='annotator.username', read_only=True)
    verified_by_username = serializers.CharField(source='verified_by.username', read_only=True)
    
    class Meta:
        model = Annotation
        fields = [
            'id', 'image', 'scan_result', 'annotator', 'annotator_username',
            'is_verified', 'verified_by', 'verified_by_username',
            'notes', 'created_at', 'updated_at', 'bounding_boxes'
        ]
        read_only_fields = ['annotator', 'verified_by']


class AIModelSerializer(serializers.ModelSerializer):
    """Serializer for AIModel model"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = AIModel
        fields = [
            'id', 'name', 'version', 'model_file', 'config_file',
            'is_active', 'accuracy', 'precision', 'recall', 'f1_score',
            'training_date', 'created_by', 'created_by_username',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_by', 'training_date']


class TrainingSessionSerializer(serializers.ModelSerializer):
    """Serializer for TrainingSession model"""
    model_name = serializers.CharField(source='model.name', read_only=True)
    trainer_username = serializers.CharField(source='trainer.username', read_only=True)
    
    class Meta:
        model = TrainingSession
        fields = [
            'id', 'name', 'model', 'model_name', 'trainer', 'trainer_username',
            'status', 'epochs', 'batch_size', 'learning_rate', 'image_size',
            'final_accuracy', 'final_loss', 'training_time', 'training_log',
            'metrics_file', 'created_at', 'started_at', 'completed_at'
        ]
        read_only_fields = ['trainer', 'training_time', 'training_log']


class ScanResultCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating ScanResult (simplified)"""
    
    class Meta:
        model = ScanResult
        fields = ['original_image', 'confidence_threshold']


class AnnotationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating Annotation"""
    
    class Meta:
        model = Annotation
        fields = ['image', 'scan_result', 'notes']


class StatisticsSerializer(serializers.Serializer):
    """Serializer for statistics data"""
    total_scans = serializers.IntegerField()
    completed_scans = serializers.IntegerField()
    detection_stats = serializers.ListField()
    daily_scans = serializers.ListField()
    avg_processing_time = serializers.FloatField(allow_null=True)
    days = serializers.IntegerField()
    start_date = serializers.CharField()
    end_date = serializers.CharField()


class DetectionRequestSerializer(serializers.Serializer):
    """Serializer for detection request"""
    confidence = serializers.FloatField(
        min_value=0.1,
        max_value=1.0,
        default=0.5,
        help_text="Confidence threshold for detection"
    )
    image = serializers.ImageField(
        help_text="Image file for detection"
    )


class DetectionResponseSerializer(serializers.Serializer):
    """Serializer for detection response"""
    success = serializers.BooleanField()
    detections = serializers.ListField()
    detection_count = serializers.IntegerField()
    processed_image_url = serializers.URLField(allow_null=True)
    processing_time = serializers.FloatField()


class ModelPerformanceSerializer(serializers.Serializer):
    """Serializer for model performance statistics"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    version = serializers.CharField()
    accuracy = serializers.FloatField(allow_null=True)
    total_detections = serializers.IntegerField()
    avg_confidence = serializers.FloatField()
    is_active = serializers.BooleanField()


class BulkAnnotationRequestSerializer(serializers.Serializer):
    """Serializer for bulk annotation requests"""
    action = serializers.ChoiceField(
        choices=['verify', 'delete', 'export']
    )
    annotation_ids = serializers.ListField(
        child=serializers.IntegerField()
    )


class BulkAnnotationResponseSerializer(serializers.Serializer):
    """Serializer for bulk annotation responses"""
    message = serializers.CharField()
    data = serializers.ListField(required=False)
    filename = serializers.CharField(required=False)