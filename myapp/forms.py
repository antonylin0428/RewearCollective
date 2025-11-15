from django import forms
from django.contrib.auth.models import User
from .models import Document, Post, UserProfile

class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            "nickname",
            "use_nickname",
        ]
        widgets = {
            "nickname": forms.TextInput(attrs={"class": "form-control"}),
            "use_nickname": forms.CheckboxInput(),
        }

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ('file', )

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['caption', 'image']
    
    image = forms.ImageField(required=True)