from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.models import User

from .models import UserProfile
from .forms import UserProfileForm
from .forms import DocumentForm
from .models import Document
from allauth.account.forms import AddEmailForm




def _require_role(request, required_role: str):
    """
    Small helper to enforce role-based access.
    If the user doesn't match the role, redirect to dashboard with a message.
    """
    profile = UserProfile.objects.get(user=request.user)
    if profile.role != required_role:
        messages.error(request, f"{required_role}s only.")
        return False, profile
    return True, profile


@login_required
def dashboard(request):
    """
    Minimal dashboard that:
    - Shows the user's role (Student/Admin)
    - Provides links to role-specific pages
    - Always links to Profile page
    """
    profile = UserProfile.objects.get(user=request.user)
    context = {
        "profile": profile,            # access {{ profile.role }} in templates
        "role": profile.role,          # access {{ role }} if you prefer
    }
    return render(request, "account/profile.html", context)


# @login_required
# def profile_view(request):
#     """
#     A basic profile page for the logged-in user.
#     Displays username, role, campus location, and bio.
#     """
#     profile = UserProfile.objects.get(user=request.user)
#     return render(request, "profile.html", {"profile": profile})


@login_required
def student_resources(request):
    """
    Student-only placeholder page representing 'student functionality'.
    (E.g., posting clothing items, browsing swaps, reading sustainability guides.)
    Not fully implemented, but demonstrates role-gated functionality.
    """
    ok, profile = _require_role(request, "Student")
    if not ok:
        return redirect("dashboard")

    # You can add forms or actions here later; for now it's a simple page.
    return render(request, "student_resources.html", {"profile": profile})


@login_required
def admin_panel(request):
    """
    Admin-only page representing 'admin functionality'.
    Shows a simple summary of users by role as a stand-in for reports/graphs.
    """
    ok, profile = _require_role(request, "Admin")
    if not ok:
        return redirect("dashboard")

    # Simple stats: how many Students vs Admins
    total_users = User.objects.count()
    student_count = UserProfile.objects.filter(role="Student").count()
    admin_count = UserProfile.objects.filter(role="Admin").count()

    # Recent signups (latest 10)
    recent_profiles = (
        UserProfile.objects
        .select_related("user")
        .order_by("-user__date_joined")[:10]
    )

    ctx = {
        "profile": profile,
        "total_users": total_users,
        "student_count": student_count,
        "admin_count": admin_count,
        "recent_profiles": recent_profiles,
    }
    return render(request, "admin_panel.html", ctx)

def profile_settings(request):
    email_form = AddEmailForm(request.POST or None)
    profile_form = UserProfileForm(request.POST or None, instance=request.user)

    if request.method == "POST":
        email_valid = email_form.is_valid()
        profile_valid = profile_form.is_valid()

        if email_valid and profile_valid:
            email_form.save(request)
            profile_form.save()
            return redirect("account_profile")

    return render(request, "account/profile.html", {
        "email_form": email_form,
        "profile_form": profile_form,
    })

@login_required
def profile_view(request):
    user = request.user
    if request.method == "POST":
        user.email = request.POST.get("email")
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.save()
        return redirect("account_profile")  # reload page
    return render(request, "account/profile.html")

@login_required
def upload_file(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.user = request.user
            doc.save()
            return redirect('file_list')
    else:
        form = DocumentForm()
    return render(request, 'upload.html', {'form': form})

@login_required
def file_list(request):
    files = Document.objects.filter(user=request.user)
    return render(request, 'file_list.html', {'files': files})