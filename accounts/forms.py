from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile


class CustomUserCreationForm(UserCreationForm):
    """Custom user registration form"""
    
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    user_type = forms.ChoiceField(
        choices=[
            ('radiologist', 'Radiologist'),
            ('surgeon', 'Surgeon'),
            ('trainer', 'AI Trainer'),
            ('viewer', 'Viewer'),
        ],
        required=True
    )
    phone = forms.CharField(max_length=20, required=False)
    department = forms.CharField(max_length=100, required=False)
    institution = forms.CharField(max_length=200, required=False)
    
    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "user_type", 
                 "phone", "department", "institution", "password1", "password2")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        
        if commit:
            user.save()
            # Save additional fields to user profile or extend user model
            user.user_type = self.cleaned_data["user_type"]
            user.phone = self.cleaned_data["phone"]
            user.department = self.cleaned_data["department"]
            user.institution = self.cleaned_data["institution"]
            user.save()
        
        return user


class UserProfileForm(forms.ModelForm):
    """User profile update form"""
    
    class Meta:
        model = UserProfile
        fields = ['bio', 'profile_picture', 'notification_preferences']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
            'notification_preferences': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.notification_preferences:
            self.fields['notification_preferences'].initial = str(self.instance.notification_preferences)
    
    def clean_notification_preferences(self):
        """Parse notification preferences as JSON"""
        import json
        data = self.cleaned_data['notification_preferences']
        if data:
            try:
                return json.loads(data)
            except json.JSONDecodeError:
                return {}
        return {}