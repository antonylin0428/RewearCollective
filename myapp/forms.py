from django import forms
from django.contrib.auth.models import User
from .models import Document, Post

class UserProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "nickname", "use_nickname"]

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ('file', )

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['caption', 'image']
    
    image = forms.ImageField(required=True)