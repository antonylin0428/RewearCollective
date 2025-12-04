from django import forms
from django.contrib.auth.models import User
from .models import Document, Post, UserProfile
from allauth.account.forms import SignupForm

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
    price = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        label="Offer price",
        widget=forms.NumberInput(attrs={
            "placeholder": "0.00",
            "class": "price-input"
        })
    )
    message  = forms.CharField(widget=forms.Textarea, required=False, label="Message to the seller")
    
class CustomSignupForm(SignupForm):
    first_name = forms.CharField(
        max_length=30,
        label="First name",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "First name",
            }
        ),
    )
    last_name = forms.CharField(
        max_length=30,
        label="Last name",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Last name",
            }
        ),
    )

    def save(self, request):
        # Call the original save() to create the user
        user = super().save(request)
        # Attach first/last name from the form
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.save()
        return user