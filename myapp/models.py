from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=50, default='User')
    display_name = models.CharField(max_length=50, blank=True, null=True)
    use_nickname = models.BooleanField(default=False)
    nickname = models.CharField(max_length=50, blank=True, null=True)

    #profile picture
    profile_img_key = models.CharField(max_length=255, blank=True)

    #bio and sustainability interests
    bio = models.TextField(blank=True, null=True)
    sustainability_interests = models.TextField(blank=True, null=True)

    # Suspension fields
    is_suspended = models.BooleanField(default=False)
    suspended_at = models.DateTimeField(null=True, blank=True)
    suspension_reason = models.TextField(blank=True)

    @property
    def profile_img_url(self):
        if not self.profile_img_key:
            return ""
        bucket = settings.AWS_STORAGE_BUCKET_NAME
        region = settings.AWS_S3_REGION_NAME
        return f"https://{bucket}.s3.{region}.amazonaws.com/{self.profile_img_key}"
        

    def __str__(self):
        return self.user.username
    



class Conversation(models.Model):
    """
    A simple 1:1 conversation between two users.
    Enforce uniqueness of (user_a, user_b) regardless of order.
    """
    user_a = models.ForeignKey(User, on_delete=models.CASCADE, related_name="conversations_as_a")
    user_b = models.ForeignKey(User, on_delete=models.CASCADE, related_name="conversations_as_b")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user_a", "user_b"],
                name="unique_conversation_ordered",
            )
        ]

    def participants(self):
        return {self.user_a_id, self.user_b_id}

    def __str__(self):
        return f"Conversation({self.user_a.username}, {self.user_b.username})"

    @staticmethod
    def get_or_create_between(user1: User, user2: User):
        if user1.id < user2.id:
            a, b = user1, user2
        else:
            a, b = user2, user1
        convo, _ = Conversation.objects.get_or_create(user_a=a, user_b=b)
        return convo


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    borrow_request = models.ForeignKey("BorrowRequest", on_delete=models.SET_NULL, null=True, blank=True, related_name="messages")

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
            models.Index(fields=["recipient", "is_read"]),
        ]

    def __str__(self):
        return f"Msg from {self.sender.username} to {self.recipient.username}"

    @property
    def body_without_buttons(self):
        """Strip the borrow action buttons from the message body."""
        import re
        # Remove the buttons div
        return re.sub(r'<div class="borrow-action-buttons".*?</div>', '', self.body, flags=re.DOTALL)

def user_directory_path(instance, filename):
    # file will be uploaded to MEDIA_ROOT/user_<id>/<filename>
    return f'user_{instance.user.id}/{filename}'

class Document(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    file = models.FileField(upload_to=user_directory_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    image_key = models.CharField(max_length=255)
    caption = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    item = models.CharField(max_length=100, blank=True)
    clothing_size = models.CharField(max_length=20, blank=True)
    gender = models.CharField(max_length=20, blank=True)
    condition = models.CharField(max_length=50, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    pickup_address = models.CharField(max_length=255, blank=True)
    is_private = models.BooleanField(default=False)    
    saved_by = models.ManyToManyField(User, related_name="saved_posts", blank=True)
    def num_saves(self):
        return self.saved_by.count()

    is_available = models.BooleanField(default=True)

    def image_url(self):
        return f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.us-east-2.amazonaws.com/{self.image_key}"

    def average_rating(self):
        """Calculate the average rating for this post."""
        reviews = self.reviews.all()
        if not reviews:
            return None
        return sum(review.rating for review in reviews) / len(reviews)

    def review_count(self):
        """Get the number of reviews for this post."""
        return self.reviews.count()

    def __str__(self):
        return f"{self.user.username} - {self.caption[:30]}"

class BorrowRequest(models.Model):
    class Status(models.TextChoices):
        PENDING  = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        DENIED   = "DENIED", "Denied"

    post = models.ForeignKey("Post", on_delete=models.CASCADE, related_name="borrow_requests")
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name="borrow_requests_made")

    need_by  = models.DateField()
    duration = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    message_text = models.TextField(blank=True)

    # IMPORTANT: length big enough for "APPROVED"
    status = models.CharField(
        max_length=8,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)


class UserReport(models.Model):
    """
    Model to track user reports. When a user reports another user,
    admins can review and take action (including deleting the reported user).
    """
    class ReportStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        RESOLVED = 'RESOLVED', 'Resolved'
        DISMISSED = 'DISMISSED', 'Dismissed'

    class ReportReason(models.TextChoices):
        HARASSMENT = 'HARASSMENT', 'Harassment'
        SPAM = 'SPAM', 'Spam'
        INAPPROPRIATE = 'INAPPROPRIATE', 'Inappropriate Content'
        SCAM = 'SCAM', 'Scam/Fraud'
        OTHER = 'OTHER', 'Other'

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    reported_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_received')
    reason = models.CharField(max_length=20, choices=ReportReason.choices)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=ReportStatus.choices, default=ReportStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_reviewed')

    def __str__(self):
        return f"{self.reporter.username} reported {self.reported_user.username} - {self.reason}"

    class Meta:
        ordering = ['-created_at']


class PostReport(models.Model):
    """
    Model to track post reports. When a user reports a post,
    admins can review and take action (including deleting the post).
    """
    class ReportStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        RESOLVED = 'RESOLVED', 'Resolved'
        DISMISSED = 'DISMISSED', 'Dismissed'

    class ReportReason(models.TextChoices):
        SPAM = 'SPAM', 'Spam'
        INAPPROPRIATE = 'INAPPROPRIATE', 'Inappropriate Content'
        MISLEADING = 'MISLEADING', 'Misleading/False Information'
        OFFENSIVE = 'OFFENSIVE', 'Offensive Content'
        OTHER = 'OTHER', 'Other'

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='post_reports_made')
    reported_post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='reports')
    reason = models.CharField(max_length=20, choices=ReportReason.choices)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=ReportStatus.choices, default=ReportStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='post_reports_reviewed')

    def __str__(self):
        return f"{self.reporter.username} reported post {self.reported_post.id} - {self.reason}"

    class Meta:
        ordering = ['-created_at']


class Review(models.Model):
    """
    Model to track reviews for posts (items).
    Users can rate items with 1-5 stars and leave comments.
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])  # 1-5 stars
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        # Prevent duplicate reviews from same user for same post
        unique_together = ['post', 'reviewer']

    def __str__(self):
        return f"{self.reviewer.username} rated {self.post.id} - {self.rating} stars"
    

from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications_sent'
    )

    verb = models.CharField(max_length=255)

    target_content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    target_object_id = models.PositiveIntegerField(null=True, blank=True)
    target = GenericForeignKey('target_content_type', 'target_object_id')

    url = models.CharField(max_length=500, blank=True)

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient} — {self.verb}"