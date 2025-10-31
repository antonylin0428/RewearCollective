from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.db import models

from .models import UserProfile, Conversation, Message
from .forms import UserProfileForm
from .forms import DocumentForm
from .models import Document
from allauth.account.forms import AddEmailForm
import boto3
from django.conf import settings
from django.core.files.base import ContentFile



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
    if request.method == 'POST' and 'file' in request.FILES:
        my_file = request.FILES['file']
        uploaded_file = ContentFile(my_file.read())

        # Initialize S3 client
        s3 = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )

        bucket_name = settings.AWS_STORAGE_BUCKET_NAME
        content_type = my_file.content_type

        # Example: user_5/filename.pdf
        upload_key = f"user_{request.user.id}/{my_file.name}"

        # Upload file
        s3.upload_fileobj(
            uploaded_file,
            bucket_name,
            upload_key,
            ExtraArgs={
                'ContentType': content_type,
                'ACL': 'public-read'}
        )

        # Construct file URL
        s3_url = f"https://{bucket_name}.s3.us-east-2.amazonaws.com/{upload_key}"

        # Save to your Document model
        Document.objects.create(
            user=request.user,
            file=upload_key  # just the S3 path, not the full URL
        )   

        return render(request, 'upload_success.html', {'url': s3_url})

    return render(request, 'upload.html')

@login_required
def file_list(request):
    files = Document.objects.filter(user=request.user)
    return render(request, 'file_list.html', {'files': files})



@login_required
def conversations_list(request):
    """
    Return the current user's conversations with last message preview.
    JSON response for easy front-end integration.
    """
    uid = request.user.id
    convos = (
        Conversation.objects
        .filter(models.Q(user_a_id=uid) | models.Q(user_b_id=uid))
        .order_by("-updated_at")
    )
    data = []
    for c in convos:
        other = c.user_b if c.user_a_id == uid else c.user_a
        last_msg = c.messages.order_by("-created_at").first()
        data.append({
            "conversation_id": c.id,
            "with_user": {"id": other.id, "username": other.username},
            "last_message": {
                "id": last_msg.id if last_msg else None,
                "sender_id": last_msg.sender_id if last_msg else None,
                "body": last_msg.body if last_msg else None,
                "created_at": last_msg.created_at.isoformat() if last_msg else None,
                "is_read": last_msg.is_read if last_msg else None,
            } if last_msg else None,
        })
    return JsonResponse({"conversations": data})


@login_required
def thread_messages(request, user_id: int):
    """
    Get or create a conversation with another user and list messages.
    GET → list messages. POST → send message (body in 'body').
    """
    try:
        other_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return HttpResponseBadRequest("User does not exist")
    if other_user.id == request.user.id:
        return HttpResponseBadRequest("Cannot message yourself")

    convo = Conversation.get_or_create_between(request.user, other_user)

    if request.method == "POST":
        body = (request.POST.get("body") or "").strip()
        if not body:
            return HttpResponseBadRequest("Message body required")
        Message.objects.create(
            conversation=convo,
            sender=request.user,
            recipient=other_user,
            body=body,
        )
        return JsonResponse({"status": "sent"})

    # GET: list messages
    messages_qs = convo.messages.select_related("sender", "recipient").order_by("created_at")
    items = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "recipient_id": m.recipient_id,
            "body": m.body,
            "created_at": m.created_at.isoformat(),
            "is_read": m.is_read,
        }
        for m in messages_qs
    ]
    return JsonResponse({
        "conversation_id": convo.id,
        "with_user": {"id": other_user.id, "username": other_user.username},
        "messages": items,
    })


@login_required
def mark_read(request, conversation_id: int):
    """
    Mark all messages addressed to current user in given conversation as read.
    POST only.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    try:
        convo = Conversation.objects.get(id=conversation_id)
    except Conversation.DoesNotExist:
        return HttpResponseBadRequest("Conversation not found")

    uid = request.user.id
    if uid not in convo.participants():
        return HttpResponseForbidden("Not a participant")

    (Message.objects
        .filter(conversation=convo, recipient_id=uid, is_read=False)
        .update(is_read=True))
    return JsonResponse({"status": "ok"})