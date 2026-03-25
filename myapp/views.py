# Source: Chat GPT
# Description:  Helped with messaging system 
# Prompt: "What specific portions of a messaging system do I need to implement in Django views.py to allow users to start conversations, send messages, and view message threads?"

from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils.html import escape

from .models import UserProfile, Conversation, Message, Post, Document, BorrowRequest, UserReport, PostReport, Review, Notification
from .forms import UserProfileForm, BorrowRequestForm, UserReportForm, PostReportForm, ReviewForm
from allauth.account.forms import AddEmailForm
import boto3
from django.conf import settings
from django.core.files.base import ContentFile
from django.views.decorators.http import require_POST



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
        "profile": profile,           
        "role": profile.role,        
    }
    return render(request, "dashboard.html", context)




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

    return render(request, "student_resources.html", {"profile": profile})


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
    profile = user.userprofile   

    if request.method == "POST":

        # Update User fields
        user.email = request.POST.get("email")
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.save()

        # Update UserProfile fields
        profile.nickname = request.POST.get("nickname")

        # Convert checkbox to boolean
        profile.use_nickname = True if request.POST.get("use_nickname") == "on" else False

        # Compute display name
        if profile.use_nickname and profile.nickname:
            profile.display_name = profile.nickname.strip()
        else:
            profile.display_name = f"{user.first_name} {user.last_name}".strip()

        #bio and sustainability interests
        profile.bio = request.POST.get("bio")
        profile.sustainability_interests = request.POST.get("sustainability_interests")
        profile.save()
        
        #flash success message
        messages.success(request, "Profile updated successfully.")

        #redirect back to this profile page (same as upload_profile_img)
        return redirect("profile")

        return redirect("account_profile")

    return render(request, "account/profile.html", {
        "user": user,
        "profile": profile
    })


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

        s3_url = f"https://{bucket_name}.s3.us-east-2.amazonaws.com/{upload_key}"

        Document.objects.create(
            user=request.user,
            file=upload_key
        )   

        return render(request, 'upload_success.html', {'url': s3_url})

    return render(request, 'upload.html')

@login_required
def file_list(request):
    files = Document.objects.filter(user=request.user)
    return render(request, 'file_list.html', {'files': files})

@login_required
def delete_profile(request):
    user= request.user
    
    if request.method != "POST":
        return redirect("profile")
    # Optional: clean up S3 objects before deleting the user
    # (safe even if there are none)
    try:
        s3 = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        bucket = settings.AWS_STORAGE_BUCKET_NAME

        # Delete profile image if present
        profile = getattr(user, "userprofile", None)
        if profile and profile.profile_img_key:
            try:
                s3.delete_object(Bucket=bucket, Key=profile.profile_img_key)
            except Exception as e:
                print(f"Could not delete profile image from S3: {e}")

        # Delete post images
        for post in Post.objects.filter(user=user):
            if post.image_key:
                try:
                    s3.delete_object(Bucket=bucket, Key=post.image_key)
                except Exception as e:
                    print(f"Could not delete post image {post.image_key}: {e}")
    except Exception as e:
        # If AWS creds aren’t set up locally, don’t block deletion.
        print(f"S3 cleanup skipped or failed: {e}")

    # Log the user out BEFORE deleting the User object
    logout(request)

    # This cascades to UserProfile, Posts, Conversations, Messages, etc.
    user.delete()

    # messages.success(request, "Your account has been deleted. We're sad to see you go.")
    # Redirect to your login page or landing page
    return redirect("account_login")  # change to your login/home url name if different

@login_required
def conversations_list(request):
    """
    Display a list of all conversations for the current user.
    """
    uid = request.user.id
    convos = (
        Conversation.objects
        .filter(Q(user_a_id=uid) | Q(user_b_id=uid))
        .order_by("-updated_at")
        .prefetch_related("messages")
    )

    conversation_data = []
    for convo in convos:
        other = convo.user_b if convo.user_a_id == uid else convo.user_a
        last_msg = convo.messages.order_by("-created_at").first()
        conversation_data.append({
            "convo": convo,
            "other": other,
            "last_message": last_msg,
        })

    return render(request, "messages_list.html", {"conversations": conversation_data})


@login_required
def thread_messages(request, user_id):
    """
    Display and handle a 1:1 conversation with another user.
    GET → show thread, POST → send a message.
    """
    other_user = get_object_or_404(User, id=user_id)
    if other_user == request.user:
        return HttpResponseBadRequest("You cannot message yourself.")

    convo = Conversation.get_or_create_between(request.user, other_user)

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if not body:
            return HttpResponseBadRequest("Message body required")
        Message.objects.create(
            conversation=convo,
            sender=request.user,
            recipient=other_user,
            body=body,
        )
        convo.save()  # refresh updated_at timestamp
        return redirect("messages_thread", user_id=other_user.id)

    # mark all incoming messages as read
    Message.objects.filter(
        conversation=convo, recipient=request.user, is_read=False
    ).update(is_read=True)

    msgs = convo.messages.select_related("sender").order_by("created_at")
    return render(request, "thread.html", {
        "messages": msgs,
        "other": other_user,
    })


@login_required
def mark_read(request, conversation_id: int):
    """
    Mark all messages addressed to current user in a conversation as read.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    convo = get_object_or_404(Conversation, id=conversation_id)
    uid = request.user.id
    if uid not in convo.participants():
        return HttpResponseForbidden("Not a participant")

    Message.objects.filter(
        conversation=convo, recipient_id=uid, is_read=False
    ).update(is_read=True)

    return redirect("messages_thread", user_id=convo.user_a.id if convo.user_b_id == uid else convo.user_b.id)

@login_required
def start_conversation(request):
    """
    Show a list of all other users so the current user can start a chat.
    Clicking a name redirects to the thread view.
    """
    users = User.objects.exclude(id=request.user.id).order_by("username")
    return render(request, "start_conversation.html", {"users": users})


@login_required
@require_POST
def set_profile_img_from_document(request, doc_id: int):
    #to reuse a document that has already been uploaded

    doc = get_object_or_404(Document, id=doc_id, user=request.user)

    lower = str(doc.file).lower()
    if not lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
        return HttpResponseBadRequest("Please choose an image file (jpg, jpeg, png, webp).")

    profile = UserProfile.objects.get(user=request.user)
    profile.profile_img_key = str(doc.file)
    profile.save(update_fields=["profile_img_key"])

    messages.success(request, "Profile picture updated.")
    return redirect("profile")


@login_required
def upload_profile_img(request):
    """
    Uploads an image to S3 and sets it as the user's profile picture.
    Automatically deletes any previous profile image from S3.
    """
    if request.method == 'POST' and 'file' in request.FILES:
        my_file = request.FILES['file']

        # Ensure it's an image
        if not my_file.name.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            messages.error(request, "Please upload an image file (jpg, jpeg, png, or webp).")
            return redirect("profile")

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
        upload_key = f"user_{request.user.id}/profile_{my_file.name}"

        # Retrieve user profile
        profile, _ = UserProfile.objects.get_or_create(user=request.user)

        # Delete old profile image if it exists
        if profile.profile_img_key:
            try:
                s3.delete_object(Bucket=bucket_name, Key=profile.profile_img_key)
            except Exception as e:
                print(f"Warning: could not delete old profile image: {e}")

        # Upload new file to S3
        s3.upload_fileobj(
            uploaded_file,
            bucket_name,
            upload_key,
            ExtraArgs={
                'ContentType': content_type,
                'ACL': 'public-read'
            }
        )

        # Update profile with new key
        profile.profile_img_key = upload_key
        profile.save(update_fields=["profile_img_key"])

        # Save a record (optional, for history / listing)
        Document.objects.create(user=request.user, file=upload_key)

        messages.success(request, "Profile picture updated successfully.")
        return redirect("profile")

    messages.error(request, "No image file provided.")
    return redirect("profile")


@login_required
def feed(request):
    #read query parameters from the URL
    search_query   = request.GET.get('q', '').strip()
    size_filter    = request.GET.get('size', '')
    gender_filter  = request.GET.get('gender', '')
    cond_filter    = request.GET.get('condition', '')
    item_filter    = request.GET.get('item', '')
    min_price      = request.GET.get('min_price', '')
    max_price      = request.GET.get('max_price', '')
    include_unavailable = request.GET.get('include_unavailable', '')  # "on" when checkbox checked

    #start with available posts only by default
    posts = Post.objects.filter(is_available=True, is_private=False).order_by('-created_at')

    #if user wants to include unavailable items, show all
    if include_unavailable == 'on':
        posts = Post.objects.all().order_by('-created_at')

    #free-text search (item, caption, pickup address)
    if search_query:
        posts = posts.filter(
            Q(item__icontains=search_query) |
            Q(caption__icontains=search_query) |
            Q(pickup_address__icontains=search_query)
        )

    #filters
    if size_filter:
        posts = posts.filter(clothing_size=size_filter)

    if gender_filter:
        posts = posts.filter(gender=gender_filter)

    if cond_filter:
        posts = posts.filter(condition=cond_filter)

    if item_filter:
        posts = posts.filter(item=item_filter)

    if min_price:
        posts = posts.filter(price__gte=min_price)

    if max_price:
        posts = posts.filter(price__lte=max_price)

    context = {
        'posts': posts,
        'search_query': search_query,
        'size_filter': size_filter,
        'gender_filter': gender_filter,
        'cond_filter': cond_filter,
        'item_filter': item_filter,
        'min_price': min_price,
        'max_price': max_price,
        'include_unavailable': include_unavailable,
    }
    return render(request, 'feed.html', context)

@login_required
def my_posts(request):
    posts = Post.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'my_posts.html', {'posts': posts})

@login_required
def create_post(request, post_id=None):
    # If post_id is provided, we're editing
    post = None
    if post_id:
        post = get_object_or_404(Post, id=post_id, user=request.user)

    if request.method == 'POST':
        caption = request.POST.get('caption')
        image = request.FILES.get('image')
        item = request.POST.get('item')
        clothing_size = request.POST.get('clothing_size')
        gender = request.POST.get('gender')
        condition = request.POST.get('condition')
        price = request.POST.get('price') or None
        pickup_address = request.POST.get('pickup_address', '').strip()
        is_private = request.POST.get('is_private') == 'on'

        # For editing, image is optional
        if not post and not image:
            messages.error(request, "Please select an image to upload.")
            return redirect('create_post')

        s3 = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        bucket_name = settings.AWS_STORAGE_BUCKET_NAME

        # Handle image upload if new image provided
        if image:
            # Delete old image if editing
            if post and post.image_key:
                try:
                    s3.delete_object(Bucket=bucket_name, Key=post.image_key)
                except Exception as e:
                    print(f"Failed to delete old image: {e}")

            key = f"user_{request.user.id}/posts/{image.name}"
            s3.upload_fileobj(
                image,
                bucket_name,
                key,
                ExtraArgs={
                    'ContentType': image.content_type,
                    'ACL': 'public-read'
                }
            )
        else:
            # Keep existing image key when editing
            key = post.image_key if post else None

        # Create or update post
        if post:
            post.caption = caption
            post.item = item
            post.clothing_size = clothing_size
            post.gender = gender
            post.condition = condition
            post.price = price
            post.pickup_address = pickup_address
            post.is_private = is_private
            if image:
                post.image_key = key
            post.save()
            # messages.success(request, "Post updated successfully!")
        else:
            Post.objects.create(
                user=request.user,
                image_key=key,
                caption=caption,
                item=item,
                clothing_size=clothing_size,
                gender=gender,
                condition=condition,
                price=price,
                pickup_address=pickup_address,
                is_private=is_private
            )
            # messages.success(request, "Post created successfully!")

        return redirect('my_posts')

    return render(request, 'create_post.html', {'post': post})

@login_required
def delete_post(request, post_id):
    try:
        post = Post.objects.get(id=post_id, user=request.user)
    except Post.DoesNotExist:
        messages.error(request, "Post not found or you don’t have permission to delete it.")
        return redirect('my_posts')

    # Initialize S3 client
    s3 = boto3.client(
        's3',
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION_NAME
    )

    # Delete from S3 if image exists
    if post.image_key:
        try:
            s3.delete_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=post.image_key)
            print(f"Deleted from S3: {post.image_key}")
        except Exception as e:
            print(f"Failed to delete from S3: {e}")

    # Delete the Post record
    post.delete()
    # messages.success(request, "Post deleted successfully.")
    return redirect('my_posts')

@login_required
def view_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    # If the post is private and current user isn't the owner, block access
    if post.is_private and post.user != request.user:
        return HttpResponseForbidden("You do not have permission to view this post.")
        # or: raise Http404() if you’d rather pretend it doesn’t exist
    return render(request, "post_detail.html", {"post": post})


@login_required
def user_list(request):
    users = User.objects.exclude(id=request.user.id).select_related("userprofile")
    return render(request, "user_list.html", {"users": users})

@login_required
def user_profile_view(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    profile = other_user.userprofile
    posts = Post.objects.filter(user=other_user, is_private=False).order_by('-created_at')

    # Calculate average rating across all of user's posts
    all_reviews = Review.objects.filter(post__user=other_user)
    total_reviews = all_reviews.count()
    avg_rating = None
    if total_reviews > 0:
        avg_rating = sum(review.rating for review in all_reviews) / total_reviews

    return render(request, "user_profile_view.html", {
        "other_user": other_user,
        "profile": profile,
        "posts": posts,
        "avg_rating": avg_rating,
        "total_reviews": total_reviews
    })

@login_required
def toggle_save_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    user = request.user

    if user in post.saved_by.all():
        post.saved_by.remove(user)
    else:
        post.saved_by.add(user)

    return redirect(request.META.get("HTTP_REFERER", "feed"))

@login_required
def saved_posts(request):
    posts = request.user.saved_posts.all().order_by("-created_at")
    return render(request, "saved_posts.html", {"posts": posts})

@login_required
def toggle_availability(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    post.is_available = not post.is_available
    post.save()
    return redirect("my_posts")

@login_required
def borrow_item(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if post.is_private and post.user != request.user:
        messages.error(request, "You can't borrow a private post.")
    if post.user == request.user:
        messages.error(request, "You can’t borrow your own item.")
        return redirect("feed")

    if request.method == "POST":
        form = BorrowRequestForm(request.POST)
        if form.is_valid():
            br = BorrowRequest.objects.create(
                post=post,
                requester=request.user,
                need_by=form.cleaned_data["need_by"],
                duration=form.cleaned_data["duration"],
                price=form.cleaned_data["price"],
                message_text=form.cleaned_data["message"],
            )

            convo = Conversation.get_or_create_between(request.user, post.user)

            accept_url = request.build_absolute_uri(
                reverse("approve_borrow", args=[br.id])
            )
            deny_url = request.build_absolute_uri(
                reverse("deny_borrow", args=[br.id])
            )
            post_url = request.build_absolute_uri(
                reverse("view_post", args=[post.id])
            )
            profile_url = request.build_absolute_uri(
                reverse("user_profile_view", args=[request.user.id])
            )

            details_html = f"""
                <p>{request.user.userprofile.display_name} wants to borrow your clothes</p>
                <p><a href="{post_url}">View Item</a> • <a href="{profile_url}">View Borrower</a></p>
                <p>Need By:</strong> {br.need_by}</p>
                <p>Duration:</strong> {br.duration}</p>
                <p>Offer:</strong> ${br.price}</p>
                <p>Message:</strong> {br.message_text}</p>
            """

            buttons_html = f"""
                <div class="borrow-action-buttons" data-owner="{post.user_id}">
                    <a href="{accept_url}"
                    style="padding:10px 15px;background:#28a745;color:white;border-radius:8px;
                            text-decoration:none;font-weight:bold;display:inline-block;margin-right:8px;">
                    ✔ Accept
                    </a>
                    <a href="{deny_url}"
                    style="padding:10px 15px;background:#dc3545;color:white;border-radius:8px;
                            text-decoration:none;font-weight:bold;display:inline-block;">
                    ✘ Deny
                    </a>
                </div>
            """

            msg_html = details_html + "<hr>" + buttons_html


            Message.objects.create(
                conversation=convo,
                sender=request.user,
                recipient=post.user,
                body=msg_html,
                borrow_request=br
            )
            # messages.success(request, "Borrow request sent.")
            return redirect("messages_thread", user_id=post.user.id)
    else:
        form = BorrowRequestForm()

    return render(request, "borrow_form.html", {"form": form, "post": post})


@login_required
def approve_borrow(request, req_id):
    br = get_object_or_404(BorrowRequest, id=req_id)
    #only the post owner can approve
    if request.user != br.post.user:
        return HttpResponseForbidden("You can’t approve this request.")

    with transaction.atomic():
        # flip availability if the field exists and it’s still available
        if getattr(br.post, "is_available", None) is not None:
            br.post.is_available = False
            br.post.save(update_fields=["is_available"])
        # mark request approved
        br.status = BorrowRequest.Status.APPROVED
        br.save(update_fields=["status"])

        # notify borrower in the existing conversation
        convo = Conversation.get_or_create_between(request.user, br.requester)
        Message.objects.create(
            conversation=convo,
            sender=request.user,
            recipient=br.requester,
            body="Offer Accepted"
        )

    # messages.success(request, "Request approved and item marked unavailable.")
    return redirect("messages_thread", user_id=br.requester.id)


@login_required
def deny_borrow(request, req_id):
    br = get_object_or_404(BorrowRequest, id=req_id)
    if request.user != br.post.user:
        return HttpResponseForbidden("You can’t deny this request.")

    with transaction.atomic():
        br.status = BorrowRequest.Status.DENIED
        br.save(update_fields=["status"])

        convo = Conversation.get_or_create_between(request.user, br.requester)
        Message.objects.create(
            conversation=convo,
            sender=request.user,
            recipient=br.requester,
            body="Offer declined"
        )

    messages.info(request, "Request denied.")
    return redirect("messages_thread", user_id=br.requester.id)

@login_required
def report_user(request, user_id):
    """
    Allow users to report another user for inappropriate behavior.
    GET: Show report form
    POST: Submit the report
    """
    reported_user = get_object_or_404(User, id=user_id)

    # Prevent users from reporting themselves
    if reported_user == request.user:
        messages.error(request, "You cannot report yourself.")
        return redirect('user_profile_view', user_id=user_id)

    if request.method == 'POST':
        form = UserReportForm(request.POST)
        if form.is_valid():
            # Create the report but don't save yet
            report = form.save(commit=False)
            report.reporter = request.user
            report.reported_user = reported_user
            report.save()

            # messages.success(request, f"Your report has been submitted. Our team will review it shortly.")
            return redirect('user_profile_view', user_id=user_id)
    else:
        form = UserReportForm()

    return render(request, 'report_user.html', {
        'form': form,
        'reported_user': reported_user
    })

@login_required
def report_post(request, post_id):
    """
    Allow users to report a post for inappropriate content.
    GET: Show report form
    POST: Submit the report
    """
    reported_post = get_object_or_404(Post, id=post_id)

    # Prevent users from reporting their own posts
    if reported_post.user == request.user:
        messages.error(request, "You cannot report your own post.")
        return redirect('feed')

    if request.method == 'POST':
        form = PostReportForm(request.POST)
        if form.is_valid():
            # Create the report but don't save yet
            report = form.save(commit=False)
            report.reporter = request.user
            report.reported_post = reported_post
            report.save()

            # messages.success(request, f"Your report has been submitted. Our team will review it shortly.")
            return redirect('feed')
    else:
        form = PostReportForm()

    return render(request, 'report_post.html', {
        'form': form,
        'reported_post': reported_post
    })


@login_required
def get_reviews_api(request, post_id):
    """
    API endpoint to fetch reviews for a post as JSON
    """
    from django.http import JsonResponse

    post = get_object_or_404(Post, id=post_id)
    reviews = post.reviews.all().order_by('-created_at')

    reviews_data = [{
        'id': review.id,
        'reviewer_name': review.reviewer.userprofile.display_name,
        'rating': review.rating,
        'comment': review.comment,
        'created_at': review.created_at.strftime('%B %d, %Y')
    } for review in reviews]

    return JsonResponse({'reviews': reviews_data})


@login_required
def review_post(request, post_id):
    """
    Allow users to leave a review (star rating + comment) for a post.
    GET: Show review form
    POST: Submit the review
    """
    from django.http import JsonResponse

    post = get_object_or_404(Post, id=post_id)

    # Prevent users from reviewing their own posts
    if post.user == request.user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'You cannot review your own post.'})
        messages.error(request, "You cannot review your own post.")
        return redirect('feed')

    # Check if user already reviewed this post
    existing_review = Review.objects.filter(post=post, reviewer=request.user).first()

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.post = post
            review.reviewer = request.user
            review.save()

            # Return JSON for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})

            if existing_review:
                messages.success(request, "Your review has been updated!")
            else:
                messages.success(request, "Thank you for your review!")
            return redirect('feed')
        else:
            # Return JSON error for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Invalid form data'})
    else:
        form = ReviewForm(instance=existing_review)

    return render(request, 'review_post.html', {
        'form': form,
        'post': post,
        'existing_review': existing_review
    })


def custom_404_handler(request, exception):
    """
    Custom 404 handler that redirects to the feed page.
    """
    return redirect('feed')

@login_required
def notification_list(request):
    notifications = Notification.objects.filter(recipient=request.user)
    return render(request, "notifications/list.html", {"notifications": notifications})


@login_required
def mark_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notif.is_read = True
    notif.save()

    if notif.url:
        return redirect(notif.url)
    return redirect("notifications:list")


@login_required
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect("notifications:list")


# ============= ADMIN USER MANAGEMENT =============

@login_required
def admin_user_list(request):
    """
    Admin view to see all users and their status.
    Only accessible by admins.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "You must be an admin to access this page.")
        return redirect('feed')

    # Get all users with their profiles
    all_users = User.objects.select_related('userprofile').all().order_by('-date_joined')

    # Calculate stats (always based on all users)
    suspended_count = sum(1 for u in all_users if u.userprofile.is_suspended)
    active_count = len(all_users) - suspended_count

    # Apply filter based on status parameter
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'suspended':
        users = [u for u in all_users if u.userprofile.is_suspended]
    elif status_filter == 'active':
        users = [u for u in all_users if not u.userprofile.is_suspended]
    else:
        users = all_users

    return render(request, 'admin_user_list.html', {
        'users': users,
        'suspended_count': suspended_count,
        'active_count': active_count,
        'status_filter': status_filter,
    })


@login_required
def suspend_user(request, user_id):
    """
    Admin view to suspend a user.
    POST request with suspension reason required.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "You must be an admin to suspend users.")
        return redirect('feed')

    user = get_object_or_404(User, id=user_id)

    # Prevent admins from suspending themselves
    if user == request.user:
        messages.error(request, "You cannot suspend yourself.")
        return redirect('admin_user_list')

    if request.method == 'POST':
        reason = request.POST.get('suspension_reason', '').strip()
        if not reason:
            messages.error(request, "Please provide a reason for suspension.")
            return render(request, 'suspend_user.html', {'user_to_suspend': user})

        # Suspend the user
        from django.utils import timezone
        user.userprofile.is_suspended = True
        user.userprofile.suspended_at = timezone.now()
        user.userprofile.suspension_reason = reason
        user.userprofile.save()

        messages.success(request, f"User {user.username} has been suspended.")
        return redirect('admin_user_list')

    return render(request, 'suspend_user.html', {'user_to_suspend': user})

@login_required
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect('admin_user_list')

    user.delete()
    messages.success(request, "User deleted successfully.")
    return redirect('admin_user_list')



@login_required
def unsuspend_user(request, user_id):
    """
    Admin view to unsuspend a user.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "You must be an admin to unsuspend users.")
        return redirect('feed')

    user = get_object_or_404(User, id=user_id)

    # Unsuspend the user
    user.userprofile.is_suspended = False
    user.userprofile.suspended_at = None
    user.userprofile.suspension_reason = ''
    user.userprofile.save()

    messages.success(request, f"User {user.username} has been unsuspended.")
    return redirect('admin_user_list')


def suspended(request):
    """
    Page shown to suspended users.
    Shows the suspension reason and prevents access to the site.
    """
    if not request.user.is_authenticated:
        return redirect('account_login')

    if not hasattr(request.user, 'userprofile') or not request.user.userprofile.is_suspended:
        return redirect('feed')

    return render(request, 'suspended.html', {
        'suspension_reason': request.user.userprofile.suspension_reason,
        'suspended_at': request.user.userprofile.suspended_at,
    })


# ============= ADMIN REPORT MANAGEMENT =============

@login_required
def admin_post_reports(request):
    """
    Admin view to see all post reports.
    Only accessible by admins.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can view reports.")
        return redirect('feed')

    # Get all post reports
    reports = PostReport.objects.select_related('reporter', 'reported_post__user', 'reviewed_by').all()

    # Calculate stats
    pending_count = reports.filter(status='PENDING').count()
    resolved_count = reports.filter(status='RESOLVED').count()
    dismissed_count = reports.filter(status='DISMISSED').count()

    return render(request, 'admin_post_reports.html', {
        'reports': reports,
        'pending_count': pending_count,
        'resolved_count': resolved_count,
        'dismissed_count': dismissed_count,
    })


@login_required
def admin_user_reports(request):
    """
    Admin view to see all user reports.
    Only accessible by admins.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can view reports.")
        return redirect('feed')

    # Get all user reports
    reports = UserReport.objects.select_related('reporter', 'reported_user', 'reviewed_by').all()

    # Calculate stats
    pending_count = reports.filter(status='PENDING').count()
    resolved_count = reports.filter(status='RESOLVED').count()
    dismissed_count = reports.filter(status='DISMISSED').count()

    return render(request, 'admin_user_reports.html', {
        'reports': reports,
        'pending_count': pending_count,
        'resolved_count': resolved_count,
        'dismissed_count': dismissed_count,
    })


@login_required
@require_POST
def admin_delete_reported_post(request, report_id):
    """
    Admin action to delete a post from a report and mark report as resolved.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can perform this action.")
        return redirect('feed')

    report = get_object_or_404(PostReport, id=report_id)
    post = report.reported_post

    # Delete the post (similar to delete_post view)
    s3 = boto3.client(
        's3',
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION_NAME
    )

    if post.image_key:
        try:
            s3.delete_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=post.image_key)
        except Exception as e:
            print(f"Failed to delete from S3: {e}")

    post_caption = post.caption[:50] if post.caption else "Untitled"
    post.delete()

    # Mark report as resolved
    from django.utils import timezone
    report.status = 'RESOLVED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.save()

    messages.success(request, f"Post '{post_caption}' has been deleted and report marked as resolved.")
    return redirect('admin_post_reports')


@login_required
@require_POST
def admin_suspend_from_report(request, report_id):
    """
    Admin action to suspend a user from a report and mark report as resolved.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can perform this action.")
        return redirect('feed')

    report = get_object_or_404(UserReport, id=report_id)
    user = report.reported_user

    # Suspend the user
    from django.utils import timezone
    user.userprofile.is_suspended = True
    user.userprofile.suspended_at = timezone.now()
    user.userprofile.suspension_reason = f"Suspended due to report: {report.reason} - {report.description}"
    user.userprofile.save()

    # Mark report as resolved
    report.status = 'RESOLVED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.save()

    messages.success(request, f"User {user.username} has been suspended and report marked as resolved.")
    return redirect('admin_user_reports')


@login_required
@require_POST
def admin_dismiss_post_report(request, report_id):
    """
    Admin action to dismiss a post report without taking action.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can perform this action.")
        return redirect('feed')

    report = get_object_or_404(PostReport, id=report_id)

    from django.utils import timezone
    report.status = 'DISMISSED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.save()

    messages.info(request, "Report has been dismissed.")
    return redirect('admin_post_reports')


@login_required
@require_POST
def admin_dismiss_user_report(request, report_id):
    """
    Admin action to dismiss a user report without taking action.
    """
    # Check if user is admin
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, "Access denied. Only users with admin role can perform this action.")
        return redirect('feed')

    report = get_object_or_404(UserReport, id=report_id)

    from django.utils import timezone
    report.status = 'DISMISSED'
    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()
    report.save()

    messages.info(request, "Report has been dismissed.")
    return redirect('admin_user_reports')


def tutorial(request):
    return render(request, "tutorial.html")
