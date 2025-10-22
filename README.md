# ClearScan AI - Retained Surgical Instruments Detection System

ClearScan AI is an advanced medical imaging system that uses artificial intelligence to detect retained surgical instruments in radiography images. Built with Django, YOLOv5, Bootstrap, and Ajax, it provides medical professionals with real-time detection capabilities, comprehensive training tools, and detailed analytics.

## 🚀 Features

### Core Functionality
- **AI-Powered Detection**: Real-time detection of 8 types of surgical instruments using YOLOv5
- **Multi-Role Support**: Admin, AI Trainer, Radiologist, Surgeon, and Viewer roles
- **Responsive Interface**: Bootstrap 5-based responsive web interface
- **Real-Time Processing**: Ajax-based image processing with progress tracking

### Scanner Features
- **Image Upload**: Drag-and-drop interface for radiography images
- **Adjustable Confidence Thresholds**: Customize detection sensitivity
- **Detection Visualization**: Bounding boxes with instrument labels and confidence scores
- **Scan History**: Complete scan result tracking and management
- **PDF Reports**: Automated report generation with detection details

### Training System
- **Dataset Management**: Upload, organize, and manage training datasets
- **Training Jobs**: Create, monitor, and manage AI model training sessions
- **Progress Tracking**: Real-time training progress with live updates
- **Model Evaluation**: Comprehensive model performance metrics
- **Training Templates**: Reusable training configurations

### Admin Dashboard
- **System Analytics**: Comprehensive system usage and performance statistics
- **User Management**: Role-based user management and access control
- **Model Management**: Upload, download, and manage AI model versions
- **Activity Monitoring**: Real-time system activity and usage tracking

## 🛠️ Technology Stack

### Backend
- **Django 4.2.7**: Python web framework
- **Django REST Framework**: REST API development
- **Celery**: Asynchronous task processing
- **Redis**: Message broker and caching
- **YOLOv5**: Object detection model
- **PyTorch**: Deep learning framework

### Frontend
- **Bootstrap 5**: Responsive UI framework
- **Chart.js**: Data visualization
- **jQuery**: JavaScript library
- **Ajax**: Asynchronous communication

### Database
- **SQLite**: Development database
- **PostgreSQL**: Production database (configurable)

## 📋 System Requirements

### Minimum Requirements
- Python 3.8+
- 4GB RAM
- 10GB disk space
- Redis server
- Git

### Recommended Requirements
- Python 3.9+
- 8GB+ RAM
- 20GB+ disk space
- GPU support (NVIDIA CUDA)
- SSD storage

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/br41n7/clearscan.git
cd clearscan-ai
```

### 2. Run Setup Script
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### 3. Start the Development Server
```bash
# Activate virtual environment
source venv/bin/activate

# Start Celery worker (optional, for training jobs)
celery -A clearscan worker --loglevel=info

# Start Redis server (if not running)
redis-server

# Start Django server
python manage.py runserver
```

### 4. Access the Application
Open your browser and navigate to `http://127.0.0.1:8000`

## 🔧 Manual Installation

### 1. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Setup YOLOv5
```bash
git clone https://github.com/ultralytics/yolov5.git
cd yolov5
pip install -r requirements.txt
cd ..
```

### 4. Setup Database
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Superuser
```bash
python manage.py createsuperuser
```

### 6. Generate Dummy Data
```bash
python scripts/create_dummy_data.py
```

### 7. Collect Static Files
```bash
python manage.py collectstatic
```

## 📁 Project Structure

```
clearscan/
├── clearscan/                 # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                  # User management app
│   ├── models.py
│   ├── views.py
│   └── admin.py
├── scanner/                   # Core scanning functionality
│   ├── models.py
│   ├── views.py
│   ├── detection_service.py
│   └── api_views.py
├── training/                  # AI model training
│   ├── models.py
│   ├── views.py
│   ├── tasks.py
│   └── utils.py
├── dashboard/                 # Role-specific dashboards
│   └── views.py
├── templates/                 # HTML templates
├── static/                    # Static files
├── media/                     # User uploads
├── scripts/                   # Setup and utility scripts
└── requirements.txt           # Python dependencies
```

## 👥 User Roles and Permissions

### Administrator
- Full system access
- User management
- Model management
- System analytics
- Configuration settings

### AI Trainer
- Create and manage datasets
- Configure and run training jobs
- Evaluate model performance
- Upload/download models
- Training templates

### Radiologist/Surgeon
- Upload and scan images
- View scan results
- Generate reports
- Access scan history
- Annotate images

### Viewer
- View scan results (read-only)
- Access shared reports
- Limited dashboard access

## 🎯 Supported Instrument Types

1. **Scalpel** - Surgical cutting instruments
2. **Forceps** - Grasping and holding instruments
3. **Scissors** - Cutting instruments
4. **Retractor** - Tissue retraction devices
5. **Needle Holder** - Suture needle handling
6. **Suction** - Fluid removal devices
7. **Clamp** - Occlusion and clamping instruments
8. **Other** - Miscellaneous instruments

## Future Implementation

Be able to scan non-metals like gauze,towel etc.


## 📊 API Endpoints

### Scan Management
- `GET /api/scans/` - List scan results
- `POST /api/scans/` - Create new scan
- `GET /api/scans/{id}/` - Get scan details
- `PUT /api/scans/{id}/` - Update scan
- `DELETE /api/scans/{id}/` - Delete scan

### Detection Results
- `GET /api/detections/` - List detections
- `GET /api/detections/{id}/` - Get detection details

### Model Management
- `GET /api/models/` - List AI models
- `POST /api/models/` - Upload new model
- `GET /api/models/{id}/` - Get model details
- `GET /api/models/{id}/download/` - Download model file

### Training Jobs
- `GET /api/jobs/` - List training jobs
- `POST /api/jobs/` - Create training job
- `GET /api/jobs/{id}/progress/` - Get training progress
- `GET /api/jobs/{id}/logs/` - Get training logs

## 🔄 Workflow Examples

### Image Scanning Workflow
1. User logs in with scanner credentials
2. Upload radiography image via drag-and-drop
3. Set confidence threshold (optional)
4. System processes image using YOLOv5
5. Display detection results with bounding boxes
6. Generate PDF report (optional)
7. Save scan result to history

### Model Training Workflow
1. Trainer logs in and creates dataset
2. Upload training images and labels
3. Create new training job with parameters
4. Start training job (runs in background)
5. Monitor progress in real-time
6. Evaluate trained model performance
7. Deploy model if satisfactory

## 🧪 Testing

### Run Test Suite
```bash
python manage.py test
```

### Run Specific App Tests
```bash
python manage.py test scanner
python manage.py test training
python manage.py test accounts
```

### Generate Test Coverage
```bash
coverage run --source='.' manage.py test
coverage report
coverage html
```

## 🚀 Deployment

### Production Settings
1. Set `DEBUG = False` in settings.py
2. Configure `ALLOWED_HOSTS`
3. Set up production database (PostgreSQL)
4. Configure static file serving
5. Set up reverse proxy (Nginx)
6. Configure SSL certificates
7. Set up monitoring and logging

### Docker Deployment
```bash
# Build image
docker build -t clearscan-ai .

# Run container
docker run -p 8000:8000 clearscan-ai
```

## 📈 Performance Optimization

### Database Optimization
- Use database indexes for frequent queries
- Implement database connection pooling
- Use read replicas for heavy read operations
- Optimize query patterns

### Model Optimization
- Use model quantization for faster inference
- Implement model caching
- Use GPU acceleration when available
- Optimize image preprocessing

### Frontend Optimization
- Implement lazy loading for large datasets
- Use CDN for static assets
- Optimize image sizes and formats
- Implement caching strategies

## 🔒 Security Considerations

### Data Privacy
- Encrypt sensitive data at rest
- Use HTTPS for all communications
- Implement access controls and audit logging
- Regular security audits and updates

### Medical Compliance
- HIPAA compliance considerations
- Data retention policies
- Access logging and monitoring
- Secure backup and recovery

## 🤝 Contributing

### Development Setup
1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

### Code Standards
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Write tests for new features

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Documentation
- [API Documentation](docs/api.md)
- [User Guide](docs/user_guide.md)
- [Developer Guide](docs/developer_guide.md)

### Troubleshooting
- [Common Issues](docs/troubleshooting.md)
- [FAQ](docs/faq.md)

### Contact
- Email: iyanuolalegan1@gmail.com
- Issues: [GitHub Issues](https://github.com/br41n7/clearscan/issues)
- Discussions: [GitHub Discussions](https://github.com/br41n7/clearscan/discussions)

## 🙏 Acknowledgments

- [Ultralytics](https://github.com/ultralytics/yolov5) for YOLOv5 framework
- [Django](https://www.djangoproject.com/) for the web framework
- [Bootstrap](https://getbootstrap.com/) for the UI framework
- The medical imaging community for valuable feedback

## 📋 Changelog

### v1.0.0 ()
- Initial release
- Basic scanning functionality
- User management system
- Training job management
- Admin dashboard
- API endpoints

---

**ClearScan AI** - Improving patient safety through advanced AI-powered surgical instrument detection.