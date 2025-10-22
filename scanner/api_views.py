from rest_framework import viewsets, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
import json
import time
import os

from .models import ScanResult, Detection, AIModel, Annotation, TrainingSession
from .serializers import (
    ScanResultSerializer, DetectionSerializer, AIModelSerializer,
    AnnotationSerializer, TrainingSessionSerializer
)
from .detection_service import detector

User = get_user_model()


class ScanListAPI(APIView):
    """API view for listing and creating scan results"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """List user's scan results"""
        scans = ScanResult.objects.filter(user=request.user).order_by('-created_at')
        
        # Apply filters
        status_filter = request.GET.get('status')
        if status_filter:
            scans = scans.filter(status=status_filter)
        
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')
        if date_from:
            scans = scans.filter(created_at__date__gte=date_from)
        if date_to:
            scans = scans.filter(created_at__date__lte=date_to)
        
        serializer = ScanResultSerializer(scans, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        """Create new scan result"""
        serializer = ScanResultSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            
            # Process the scan asynchronously
            try:
                from .views import process_scan
                process_scan(serializer.instance)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response(
                    {'error': f'Processing failed: {str(e)}'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ScanDetailAPI(APIView):
    """API view for scan result details"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self, pk, user):
        return get_object_or_404(ScanResult, pk=pk, user=user)
    
    def get(self, request, pk):
        """Get scan result details"""
        scan = self.get_object(pk, request.user)
        serializer = ScanResultSerializer(scan)
        return Response(serializer.data)
    
    def put(self, request, pk):
        """Update scan result"""
        scan = self.get_object(pk, request.user)
        serializer = ScanResultSerializer(scan, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        """Delete scan result"""
        scan = self.get_object(pk, request.user)
        scan.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DetectionListAPI(APIView):
    """API view for listing detections"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """List detections for user's scans"""
        scan_id = request.GET.get('scan_id')
        instrument_type = request.GET.get('instrument_type')
        
        detections = Detection.objects.filter(scan_result__user=request.user)
        
        if scan_id:
            detections = detections.filter(scan_result_id=scan_id)
        
        if instrument_type:
            detections = detections.filter(instrument_type=instrument_type)
        
        serializer = DetectionSerializer(detections, many=True)
        return Response(serializer.data)


class DetectionDetailAPI(APIView):
    """API view for detection details"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self, pk):
        return get_object_or_404(
            Detection, 
            pk=pk, 
            scan_result__user=self.request.user
        )
    
    def get(self, request, pk):
        """Get detection details"""
        detection = self.get_object(pk)
        serializer = DetectionSerializer(detection)
        return Response(serializer.data)
    
    def put(self, request, pk):
        """Update detection"""
        detection = self.get_object(pk)
        serializer = DetectionSerializer(detection, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ModelListAPI(APIView):
    """API view for AI models"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """List available AI models"""
        models = AIModel.objects.all().order_by('-created_at')
        serializer = AIModelSerializer(models, many=True)
        return Response(serializer.data)


class ModelDetailAPI(APIView):
    """API view for AI model details"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self, pk):
        return get_object_or_404(AIModel, pk=pk)
    
    def get(self, request, pk):
        """Get model details"""
        model = self.get_object(pk)
        serializer = AIModelSerializer(model)
        return Response(serializer.data)
    
    def put(self, request, pk):
        """Update model (admin only)"""
        if not request.user.user_type == 'admin':
            return Response(
                {'error': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        model = self.get_object(pk)
        serializer = AIModelSerializer(model, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ModelDownloadAPI(APIView):
    """API view for downloading AI models"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, pk):
        """Download AI model file"""
        model = get_object_or_404(AIModel, pk=pk)
        
        if model.model_file:
            response = HttpResponse(
                model.model_file.open('rb').read(),
                content_type='application/octet-stream'
            )
            response['Content-Disposition'] = f'attachment; filename="{model.model_file.name}"'
            return response
        
        return Response(
            {'error': 'Model file not available'},
            status=status.HTTP_404_NOT_FOUND
        )


class AnnotationListAPI(APIView):
    """API view for annotations"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """List user's annotations"""
        annotations = Annotation.objects.filter(annotator=request.user).order_by('-created_at')
        serializer = AnnotationSerializer(annotations, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        """Create new annotation"""
        serializer = AnnotationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(annotator=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AnnotationDetailAPI(APIView):
    """API view for annotation details"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self, pk):
        return get_object_or_404(
            Annotation,
            pk=pk,
            annotator=self.request.user
        )
    
    def get(self, request, pk):
        """Get annotation details"""
        annotation = self.get_object(pk)
        serializer = AnnotationSerializer(annotation)
        return Response(serializer.data)
    
    def put(self, request, pk):
        """Update annotation"""
        annotation = self.get_object(pk)
        serializer = AnnotationSerializer(annotation, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        """Delete annotation"""
        annotation = self.get_object(pk)
        annotation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StatisticsAPI(APIView):
    """API view for statistics and analytics"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get user statistics"""
        days = int(request.GET.get('days', 30))
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # Basic scan statistics
        total_scans = ScanResult.objects.filter(
            user=request.user,
            created_at__gte=start_date
        ).count()
        
        completed_scans = ScanResult.objects.filter(
            user=request.user,
            status='completed',
            created_at__gte=start_date
        ).count()
        
        # Detection statistics
        detection_stats = Detection.objects.filter(
            scan_result__user=request.user,
            scan_result__created_at__gte=start_date
        ).values('instrument_type').annotate(
            count=Count('id'),
            avg_confidence=Avg('confidence_score')
        ).order_by('-count')
        
        # Daily scan counts
        daily_scans = ScanResult.objects.filter(
            user=request.user,
            created_at__gte=start_date
        ).extra({
            'date': "date(created_at)"
        }).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Processing time statistics
        avg_processing_time = ScanResult.objects.filter(
            user=request.user,
            status='completed',
            processing_time__isnull=False,
            created_at__gte=start_date
        ).aggregate(avg_time=Avg('processing_time'))['avg_time']
        
        data = {
            'total_scans': total_scans,
            'completed_scans': completed_scans,
            'detection_stats': list(detection_stats),
            'daily_scans': list(daily_scans),
            'avg_processing_time': avg_processing_time,
            'days': days,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
        }
        
        return Response(data)


class RealTimeDetectionAPI(APIView):
    """API view for real-time detection"""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Perform real-time detection on uploaded image"""
        try:
            if 'image' not in request.FILES:
                return Response(
                    {'error': 'No image provided'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Save uploaded file temporarily
            image_file = request.FILES['image']
            temp_filename = f"temp_detect_{int(time.time())}_{image_file.name}"
            
            # Create temp directory if it doesn't exist
            temp_dir = os.path.join('media', 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            
            temp_path = os.path.join(temp_dir, temp_filename)
            
            with open(temp_path, 'wb+') as destination:
                for chunk in image_file.chunks():
                    destination.write(chunk)
            
            # Get confidence threshold
            confidence = float(request.POST.get('confidence', 0.5))
            
            # Perform detection
            detections = detector.detect_instruments(temp_path, confidence_threshold=confidence)
            
            # Draw detections
            processed_image = detector.draw_detections(temp_path, detections)
            processed_url = None
            if processed_image:
                processed_filename = f"processed_{int(time.time())}.jpg"
                processed_path = os.path.join(temp_dir, processed_filename)
                processed_image.save(processed_path)
                processed_url = f"/media/temp/{processed_filename}"
            
            # Clean up temporary file
            try:
                os.remove(temp_path)
            except:
                pass
            
            response_data = {
                'success': True,
                'detections': detections,
                'detection_count': len(detections),
                'processed_image_url': processed_url,
                'processing_time': sum(d.get('inference_time', 0) for d in detections)
            }
            
            return Response(response_data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bulk_annotation_action(request):
    """Perform bulk actions on annotations"""
    action = request.data.get('action')
    annotation_ids = request.data.get('annotation_ids', [])
    
    if not annotation_ids:
        return Response(
            {'error': 'No annotations selected'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    annotations = Annotation.objects.filter(
        id__in=annotation_ids,
        annotator=request.user
    )
    
    if action == 'verify':
        count = annotations.update(is_verified=True, verified_by=request.user)
        return Response({'message': f'Verified {count} annotations'})
    
    elif action == 'delete':
        count = annotations.count()
        annotations.delete()
        return Response({'message': f'Deleted {count} annotations'})
    
    elif action == 'export':
        # Export annotations data
        export_data = []
        for annotation in annotations:
            data = {
                'id': annotation.id,
                'image': annotation.image.name,
                'notes': annotation.notes,
                'is_verified': annotation.is_verified,
                'created_at': annotation.created_at.isoformat(),
                'bounding_boxes': []
            }
            
            for bbox in annotation.bounding_boxes.all():
                data['bounding_boxes'].append({
                    'instrument_type': bbox.instrument_type,
                    'x': bbox.x,
                    'y': bbox.y,
                    'width': bbox.width,
                    'height': bbox.height
                })
            
            export_data.append(data)
        
        return Response({
            'data': export_data,
            'filename': f'annotations_export_{int(time.time())}.json'
        })
    
    else:
        return Response(
            {'error': 'Invalid action'},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def model_performance_stats(request):
    """Get model performance statistics"""
    models = AIModel.objects.all().order_by('-created_at')
    
    stats = []
    for model in models:
        # Get recent scan results using this model
        recent_scans = ScanResult.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30),
            status='completed'
        )
        
        # Calculate performance metrics
        total_detections = Detection.objects.filter(
            scan_result__in=recent_scans
        ).count()
        
        avg_confidence = Detection.objects.filter(
            scan_result__in=recent_scans
        ).aggregate(avg_conf=Avg('confidence_score'))['avg_conf'] or 0
        
        stats.append({
            'id': model.id,
            'name': model.name,
            'version': model.version,
            'accuracy': model.accuracy,
            'total_detections': total_detections,
            'avg_confidence': avg_confidence,
            'is_active': model.is_active
        })
    
    return Response(stats)