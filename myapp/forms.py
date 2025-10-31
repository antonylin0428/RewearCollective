from django import forms
from django.contrib.auth.models import User
from .models import Document

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ('file', )
