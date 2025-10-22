#!/usr/bin/env python3
"""
Dummy data generator for ClearScan AI system.
This script creates sample X-ray images with surgical instruments for testing.
"""

import os
import sys
import django
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import random
import json
from datetime import datetime, timedelta

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'clearscan.settings')
django.setup()

from django.contrib.auth import get_user_model
from scanner.models import ScanResult, Detection, AIModel
from training.models import Dataset, TrainingJob

User = get_user_model()


class DummyDataGenerator:
    """Generate dummy data for ClearScan testing"""
    
    def __init__(self):
        self.output_dir = os.path.join('media', 'dummy_data')
        self.images_dir = os.path.join(self.output_dir, 'images')
        self.labels_dir = os.path.join(self.output_dir, 'labels')
        
        # Create directories
        os.makedirs(self.images_dir, exist_ok=True)
        os.makedirs(self.labels_dir, exist_ok=True)
        
        # Instrument types and colors
        self.instrument_types = {
            'scalpel': {'color': (100, 100, 100), 'shape': 'line'},
            'forceps': {'color': (150, 150, 150), 'shape': 'scissor'},
            'scissors': {'color': (120, 120, 120), 'shape': 'scissor'},
            'retractor': {'color': (180, 180, 180), 'shape': 'hook'},
            'needle_holder': {'color': (140, 140, 140), 'shape': 'clamp'},
            'suction': {'color': (160, 160, 160), 'shape': 'tube'},
            'clamp': {'color': (130, 130, 130), 'shape': 'clamp'},
            'other': {'color': (110, 110, 110), 'shape': 'rectangle'}
        }
    
    def create_xray_background(self, width=800, height=600):
        """Create a dummy X-ray background image"""
        # Create a dark background
        image = Image.new('L', (width, height), 20)
        draw = ImageDraw.Draw(image)
        
        # Add some noise to simulate X-ray texture
        for _ in range(width * height // 100):
            x = random.randint(0, width - 1)
            y = random.randint(0, height - 1)
            intensity = random.randint(10, 40)
            draw.point((x, y), fill=intensity)
        
        # Add some anatomical structures (simplified)
        # Draw a faint rib-like structure
        for i in range(3):
            y_start = 100 + i * 150
            draw.arc([(100, y_start), (width - 100, y_start + 80)], 
                    start=0, end=180, fill=25, width=3)
        
        # Draw spine shadow
        spine_x = width // 2
        for y in range(50, height - 50):
            width_variation = random.randint(8, 12)
            draw.line([(spine_x - width_variation, y), (spine_x + width_variation, y)], 
                     fill=22, width=1)
        
        return image
    
    def draw_instrument(self, draw, instrument_type, x, y, size, rotation=0):
        """Draw a surgical instrument on the image"""
        instrument_info = self.instrument_types[instrument_type]
        color = instrument_info['color']
        shape = instrument_info['shape']
        
        if shape == 'line':
            # Draw scalpel-like line
            end_x = x + int(size * np.cos(np.radians(rotation)))
            end_y = y + int(size * np.sin(np.radians(rotation)))
            draw.line([(x, y), (end_x, end_y)], fill=color, width=3)
            
            # Add blade tip
            tip_x = x + int(size * 1.2 * np.cos(np.radians(rotation + 180)))
            tip_y = y + int(size * 1.2 * np.sin(np.radians(rotation + 180)))
            draw.line([(x, y), (tip_x, tip_y)], fill=color, width=2)
            
        elif shape == 'scissor':
            # Draw scissor-like shape
            angle1 = rotation + 30
            angle2 = rotation - 30
            length = size // 2
            
            end1_x = x + int(length * np.cos(np.radians(angle1)))
            end1_y = y + int(length * np.sin(np.radians(angle1)))
            end2_x = x + int(length * np.cos(np.radians(angle2)))
            end2_y = y + int(length * np.sin(np.radians(angle2)))
            
            draw.line([(x, y), (end1_x, end1_y)], fill=color, width=4)
            draw.line([(x, y), (end2_x, end2_y)], fill=color, width=4)
            
        elif shape == 'hook':
            # Draw retractor-like hook
            points = []
            for i in range(10):
                angle = rotation + i * 18
                radius = size if i < 5 else size - i * 2
                px = x + int(radius * np.cos(np.radians(angle)))
                py = y + int(radius * np.sin(np.radians(angle)))
                points.append((px, py))
            
            if len(points) > 2:
                draw.line(points, fill=color, width=3)
                
        elif shape == 'tube':
            # Draw suction-like tube
            width = size // 4
            draw.rectangle([x - width//2, y - size//2, x + width//2, y + size//2], 
                          fill=color)
            
        elif shape == 'clamp':
            # Draw clamp-like shape
            width = size // 3
            draw.rectangle([x - size//2, y - width//2, x + size//2, y + width//2], 
                          fill=color)
            # Add handle
            draw.line([(x - size//2, y), (x - size, y)], fill=color, width=2)
            draw.line([(x + size//2, y), (x + size, y)], fill=color, width=2)
            
        elif shape == 'rectangle':
            # Generic rectangular instrument
            draw.rectangle([x - size//2, y - size//3, x + size//2, y + size//3], 
                          fill=color)
        
        # Return bounding box coordinates
        bbox_size = max(size, 20)
        return {
            'x': max(0, x - bbox_size),
            'y': max(0, y - bbox_size),
            'width': bbox_size * 2,
            'height': bbox_size * 2
        }
    
    def create_dummy_image(self, image_id):
        """Create a single dummy X-ray image with instruments"""
        # Create X-ray background
        image = self.create_xray_background(800, 600)
        draw = ImageDraw.Draw(image)
        
        # Random number of instruments (1-5)
        num_instruments = random.randint(1, 5)
        instruments = []
        
        for i in range(num_instruments):
            # Random instrument type
            instrument_type = random.choice(list(self.instrument_types.keys()))
            
            # Random position
            x = random.randint(100, 700)
            y = random.randint(100, 500)
            size = random.randint(40, 120)
            rotation = random.randint(0, 360)
            
            # Draw instrument
            bbox = self.draw_instrument(draw, instrument_type, x, y, size, rotation)
            
            # Add some noise around the instrument
            for _ in range(20):
                noise_x = x + random.randint(-size//2, size//2)
                noise_y = y + random.randint(-size//2, size//2)
                noise_intensity = random.randint(40, 80)
                draw.point((noise_x, noise_y), fill=noise_intensity)
            
            instruments.append({
                'type': instrument_type,
                'bbox': bbox,
                'confidence': random.uniform(0.7, 0.95)
            })
        
        # Save image
        image_path = os.path.join(self.images_dir, f'dummy_{image_id:04d}.png')
        image.save(image_path, 'PNG')
        
        # Create corresponding label file (YOLO format)
        label_path = os.path.join(self.labels_dir, f'dummy_{image_id:04d}.txt')
        
        with open(label_path, 'w') as f:
            for instrument in instruments:
                # Convert to YOLO format (normalized coordinates)
                img_w, img_h = image.size
                bbox = instrument['bbox']
                
                # Get class index
                class_names = ['scalpel', 'forceps', 'scissors', 'retractor', 'needle_holder', 'suction', 'clamp', 'other']
                class_id = class_names.index(instrument['type'])
                
                # Calculate normalized center and dimensions
                center_x = (bbox['x'] + bbox['width'] / 2) / img_w
                center_y = (bbox['y'] + bbox['height'] / 2) / img_h
                width = bbox['width'] / img_w
                height = bbox['height'] / img_h
                
                f.write(f"{class_id} {center_x:.6f} {center_y:.6f} {width:.6f} {height:.6f}\n")
        
        return image_path, label_path, instruments
    
    def generate_training_data(self, num_images=100):
        """Generate training data"""
        print(f"Generating {num_images} training images...")
        
        all_instruments = []
        for i in range(num_images):
            image_path, label_path, instruments = self.create_dummy_image(i)
            all_instruments.extend(instruments)
            
            if (i + 1) % 10 == 0:
                print(f"Generated {i + 1}/{num_images} images")
        
        print(f"Training data generation completed!")
        print(f"Images saved to: {self.images_dir}")
        print(f"Labels saved to: {self.labels_dir}")
        
        # Print statistics
        instrument_counts = {}
        for instrument in all_instruments:
            instrument_counts[instrument['type']] = instrument_counts.get(instrument['type'], 0) + 1
        
        print("\nInstrument distribution:")
        for instrument_type, count in instrument_counts.items():
            print(f"  {instrument_type}: {count}")
        
        return all_instruments
    
    def create_database_entries(self):
        """Create database entries for testing"""
        print("Creating database entries...")
        
        # Create test users if they don't exist
        users_created = 0
        
        # Admin user
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@clearscan.com',
                password='admin123',
                user_type='admin',
                first_name='Admin',
                last_name='User'
            )
            users_created += 1
        
        # Test users for different roles
        test_users = [
            {'username': 'trainer1', 'user_type': 'trainer', 'first_name': 'AI', 'last_name': 'Trainer'},
            {'username': 'radiologist1', 'user_type': 'radiologist', 'first_name': 'Dr. Sarah', 'last_name': 'Smith'},
            {'username': 'surgeon1', 'user_type': 'surgeon', 'first_name': 'Dr. John', 'last_name': 'Doe'},
            {'username': 'viewer1', 'user_type': 'viewer', 'first_name': 'Test', 'last_name': 'Viewer'},
        ]
        
        for user_data in test_users:
            if not User.objects.filter(username=user_data['username']).exists():
                User.objects.create_user(
                    username=user_data['username'],
                    email=f"{user_data['username']}@clearscan.com",
                    password='password123',
                    **{k: v for k, v in user_data.items() if k != 'username'}
                )
                users_created += 1
        
        print(f"Created {users_created} new users")
        
        # Create a dummy AI model
        if not AIModel.objects.filter(name='Dummy YOLOv5 Model').exists():
            model = AIModel.objects.create(
                name='Dummy YOLOv5 Model',
                version='1.0.0',
                is_active=True,
                accuracy=0.85,
                precision=0.82,
                recall=0.88,
                f1_score=0.85,
                description='Dummy model for testing purposes',
                created_by=User.objects.get(username='trainer1')
            )
            print("Created dummy AI model")
        
        # Create dummy dataset
        if not Dataset.objects.filter(name='Dummy Training Dataset').exists():
            dataset = Dataset.objects.create(
                name='Dummy Training Dataset',
                description='Automatically generated dummy dataset for testing',
                data_dir=self.output_dir,
                created_by=User.objects.get(username='trainer1'),
                total_images=100,
                total_annotations=350,
                instrument_types=['scalpel', 'forceps', 'scissors', 'retractor', 'needle_holder', 'suction', 'clamp', 'other'],
                is_ready=True
            )
            print("Created dummy dataset")
        
        # Create some dummy scan results
        scanner_user = User.objects.get(username='radiologist1')
        scans_created = 0
        
        for i in range(20):
            # Generate dummy image
            image_path, label_path, instruments = self.create_dummy_image(i + 1000)
            
            # Create scan result
            scan = ScanResult.objects.create(
                user=scanner_user,
                original_image=image_path.replace('media/', ''),
                status='completed',
                confidence_threshold=0.5,
                detection_count=len(instruments),
                processing_time=random.uniform(1.5, 3.5),
                image_width=800,
                image_height=600
            )
            
            # Create detections
            for instrument in instruments:
                Detection.objects.create(
                    scan_result=scan,
                    instrument_type=instrument['type'],
                    confidence_score=instrument['confidence'],
                    bounding_box=instrument['bbox']
                )
            
            scans_created += 1
        
        print(f"Created {scans_created} dummy scan results")
        print("Database entries creation completed!")


def main():
    """Main function to generate dummy data"""
    generator = DummyDataGenerator()
    
    # Generate training data
    generator.generate_training_data(100)
    
    # Create database entries
    generator.create_database_entries()
    
    print("\n" + "="*50)
    print("Dummy data generation completed successfully!")
    print("="*50)
    print("\nLogin credentials:")
    print("Admin: admin / admin123")
    print("Trainer: trainer1 / password123")
    print("Radiologist: radiologist1 / password123")
    print("Surgeon: surgeon1 / password123")
    print("Viewer: viewer1 / password123")


if __name__ == '__main__':
    main()