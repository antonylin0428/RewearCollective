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
        fields = [ "nickname", "use_nickname", "bio", "sustainability_interests",]
        widgets = {
            "nickname": forms.TextInput(attrs={"class": "form-control"}),
            "use_nickname": forms.CheckboxInput(),
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 3}), 
            "sustainability_interests": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ('file', )

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['caption', 'image', 'item', 'clothing_size', 'gender', 'condition', 'price', 'pickup_address']
    
    image = forms.ImageField(required=True)

class BorrowRequestForm(forms.Form):
    need_by = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}))
    duration = forms.CharField(max_length=50, label="How long?")
    price    = forms.DecimalField(max_digits=8, decimal_places=2, label="Offer price")
    message  = forms.CharField(widget=forms.Textarea, required=False, label="Message to the seller")