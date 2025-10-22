import os
import cv2
import torch
import numpy as np
from PIL import Image
import time
from django.conf import settings
from django.core.files.base import ContentFile
from io import BytesIO
from .models import Detection, AIModel
import logging

logger = logging.getLogger('clearscan')


class YOLOv5Detector:
    """YOLOv5 based surgical instrument detector"""
    
    def __init__(self, model_path=None, confidence_threshold=0.5):
        """
        Initialize the YOLOv5 detector
        
        Args:
            model_path: Path to the YOLOv5 model file
            confidence_threshold: Minimum confidence score for detections
        """
        self.model_path = model_path or settings.YOLOV5_MODEL_PATH
        self.confidence_threshold = confidence_threshold
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.class_names = [
            'scalpel', 'forceps', 'scissors', 'retractor', 
            'needle_holder', 'suction', 'clamp', 'other'
        ]
        self._load_model()
    
    def _load_model(self):
        """Load the YOLOv5 model"""
        try:
            # Load YOLOv5 model
            self.model = torch.hub.load('ultralytics/yolov5', 'custom', 
                                       path=self.model_path, device=self.device)
            self.model.conf = self.confidence_threshold
            self.model.iou = 0.45  # IoU threshold for NMS
            logger.info(f"YOLOv5 model loaded successfully on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load YOLOv5 model: {str(e)}")
            # Fallback to pre-trained model
            try:
                self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', device=self.device)
                self.model.conf = self.confidence_threshold
                logger.warning("Using default YOLOv5s model as fallback")
            except Exception as fallback_error:
                logger.error(f"Failed to load fallback model: {str(fallback_error)}")
                self.model = None
    
    def preprocess_image(self, image_path):
        """
        Preprocess image for detection
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image
        """
        try:
            # Load and preprocess image
            image = Image.open(image_path).convert('RGB')
            
            # Convert to numpy array
            image_np = np.array(image)
            
            # Basic preprocessing
            if image_np.shape[2] == 4:  # RGBA
                image_np = image_np[:, :, :3]
            
            return image_np
            
        except Exception as e:
            logger.error(f"Error preprocessing image: {str(e)}")
            return None
    
    def detect_instruments(self, image_path, confidence_threshold=None):
        """
        Detect surgical instruments in an image
        
        Args:
            image_path: Path to the image file
            confidence_threshold: Override default confidence threshold
            
        Returns:
            List of detection results
        """
        if self.model is None:
            logger.error("Model not loaded")
            return []
        
        if confidence_threshold is not None:
            self.model.conf = confidence_threshold
        
        try:
            # Preprocess image
            image = self.preprocess_image(image_path)
            if image is None:
                return []
            
            # Perform inference
            start_time = time.time()
            results = self.model(image)
            inference_time = time.time() - start_time
            
            # Process results
            detections = []
            detection_info = results.xyxy[0].cpu().numpy()  # x1, y1, x2, y2, confidence, class
            
            for det in detection_info:
                x1, y1, x2, y2, confidence, class_id = det
                
                if confidence >= (confidence_threshold or self.confidence_threshold):
                    class_id = int(class_id)
                    if class_id < len(self.class_names):
                        instrument_type = self.class_names[class_id]
                        
                        # Convert to x, y, width, height format
                        x = int(x1)
                        y = int(y1)
                        width = int(x2 - x1)
                        height = int(y2 - y1)
                        
                        detection = {
                            'instrument_type': instrument_type,
                            'confidence_score': float(confidence),
                            'bounding_box': {
                                'x': x,
                                'y': y,
                                'width': width,
                                'height': height
                            },
                            'inference_time': inference_time
                        }
                        detections.append(detection)
            
            logger.info(f"Detected {len(detections)} instruments in {inference_time:.3f}s")
            return detections
            
        except Exception as e:
            logger.error(f"Error during detection: {str(e)}")
            return []
    
    def draw_detections(self, image_path, detections, output_path=None):
        """
        Draw bounding boxes on image
        
        Args:
            image_path: Path to input image
            detections: List of detection results
            output_path: Path to save output image
            
        Returns:
            Processed image as PIL Image
        """
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return None
            
            # Define colors for different instrument types
            colors = {
                'scalpel': (255, 0, 0),      # Red
                'forceps': (0, 255, 0),      # Green
                'scissors': (0, 0, 255),     # Blue
                'retractor': (255, 255, 0),  # Cyan
                'needle_holder': (255, 0, 255), # Magenta
                'suction': (0, 255, 255),    # Yellow
                'clamp': (128, 0, 128),      # Purple
                'other': (128, 128, 128)     # Gray
            }
            
            # Draw detections
            for detection in detections:
                bbox = detection['bounding_box']
                instrument_type = detection['instrument_type']
                confidence = detection['confidence_score']
                
                x, y, w, h = bbox['x'], bbox['y'], bbox['width'], bbox['height']
                color = colors.get(instrument_type, (255, 255, 255))
                
                # Draw bounding box
                cv2.rectangle(image, (x, y), (x + w, y + h), color, 2)
                
                # Draw label
                label = f"{instrument_type}: {confidence:.2f}"
                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                
                # Draw label background
                cv2.rectangle(image, (x, y - label_size[1] - 10), 
                             (x + label_size[0], y), color, -1)
                
                # Draw label text
                cv2.putText(image, label, (x, y - 5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
            
            # Convert to PIL Image
            processed_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            
            # Save if output path provided
            if output_path:
                processed_image.save(output_path)
            
            return processed_image
            
        except Exception as e:
            logger.error(f"Error drawing detections: {str(e)}")
            return None
    
    def update_confidence_threshold(self, threshold):
        """Update confidence threshold for detection"""
        self.confidence_threshold = threshold
        if self.model is not None:
            self.model.conf = threshold
        logger.info(f"Confidence threshold updated to {threshold}")


def create_dummy_training_data(output_dir, num_images=100):
    """
    Create dummy X-ray images with synthetic surgical instruments for training
    
    Args:
        output_dir: Directory to save training data
        num_images: Number of images to generate
    """
    import os
    import random
    from PIL import Image, ImageDraw
    import json
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'images'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'labels'), exist_ok=True)
    
    instrument_types = ['scalpel', 'forceps', 'scissors', 'retractor', 
                       'needle_holder', 'suction', 'clamp', 'other']
    
    annotations = []
    
    for i in range(num_images):
        # Create a dummy X-ray image (black background with some noise)
        image = Image.new('RGB', (640, 640), color='black')
        draw = ImageDraw.Draw(image)
        
        # Add some random noise to simulate X-ray texture
        for _ in range(1000):
            x = random.randint(0, 640)
            y = random.randint(0, 640)
            gray_val = random.randint(20, 60)
            draw.point((x, y), fill=(gray_val, gray_val, gray_val))
        
        # Add synthetic surgical instruments
        image_annotations = []
        num_instruments = random.randint(0, 5)
        
        for j in range(num_instruments):
            instrument_type = random.choice(instrument_types)
            
            # Random position and size
            x = random.randint(50, 540)
            y = random.randint(50, 540)
            w = random.randint(30, 100)
            h = random.randint(10, 40)
            
            # Draw rectangle to represent instrument
            brightness = random.randint(150, 255)
            draw.rectangle([x, y, x+w, y+h], fill=(brightness, brightness, brightness), 
                          outline=(255, 255, 255))
            
            # Add to annotations (YOLO format: class_id x_center y_center width height)
            class_id = instrument_types.index(instrument_type)
            x_center = (x + w/2) / 640
            y_center = (y + h/2) / 640
            width = w / 640
            height = h / 640
            
            image_annotations.append({
                'class_id': class_id,
                'x_center': x_center,
                'y_center': y_center,
                'width': width,
                'height': height
            })
        
        # Save image
        image_path = os.path.join(output_dir, 'images', f'image_{i:04d}.jpg')
        image.save(image_path)
        
        # Save label in YOLO format
        label_path = os.path.join(output_dir, 'labels', f'image_{i:04d}.txt')
        with open(label_path, 'w') as f:
            for ann in image_annotations:
                f.write(f"{ann['class_id']} {ann['x_center']} {ann['y_center']} "
                       f"{ann['width']} {ann['height']}\n")
        
        annotations.append({
            'image_file': f'image_{i:04d}.jpg',
            'label_file': f'image_{i:04d}.txt',
            'annotations': image_annotations
        })
    
    # Save annotations JSON
    with open(os.path.join(output_dir, 'annotations.json'), 'w') as f:
        json.dump(annotations, f, indent=2)
    
    logger.info(f"Created {num_images} dummy training images in {output_dir}")
    return annotations


# Initialize detector instance
detector = YOLOv5Detector()