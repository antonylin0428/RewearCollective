from django.contrib import admin
from django.utils.html import format_html
from .models import Conversation, Message, UserReport, PostReport


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user_a", "user_b", "created_at", "updated_at")
    search_fields = ("user_a__username", "user_b__username")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "sender", "recipient", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("sender__username", "recipient__username", "body")


@admin.register(UserReport)
class UserReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reporter", "reported_user", "reason", "status_badge", "created_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("reporter__username", "reported_user__username", "description")
    readonly_fields = ("created_at", "reviewed_at")

    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of reports themselves
        return False

    fieldsets = (
        ("Report Information", {
            "fields": ("reporter", "reported_user", "reason", "description")
        }),
        ("Status", {
            "fields": ("status", "reviewed_by", "reviewed_at")
        }),
        ("Timestamps", {
            "fields": ("created_at",)
        }),
    )

    def status_badge(self, obj):
        colors = {
            'PENDING': '#ffc107',
            'RESOLVED': '#28a745',
            'DISMISSED': '#6c757d',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background:{}; color:white; padding:4px 8px; border-radius:4px; font-weight:bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = "Status"

    actions = ['delete_reported_users', 'mark_as_dismissed']

    def delete_reported_users(self, request, queryset):
        from django.utils import timezone
        count = 0
        for report in queryset:
            if report.reported_user:
                # Update report status BEFORE deleting the user
                report.status = 'RESOLVED'
                report.reviewed_by = request.user
                report.reviewed_at = timezone.now()
                report.save()
                # Now delete the user
                report.reported_user.delete()
                count += 1
        self.message_user(request, f"{count} user(s) have been deleted and reports marked as resolved.")
    delete_reported_users.short_description = "Delete reported users and mark as Resolved"

    def mark_as_dismissed(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='DISMISSED', reviewed_by=request.user, reviewed_at=timezone.now())
    mark_as_dismissed.short_description = "Mark selected reports as Dismissed"


@admin.register(PostReport)
class PostReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reporter", "reported_post_info", "reason", "status_badge", "created_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("reporter__username", "reported_post__user__username", "description")
    readonly_fields = ("created_at", "reviewed_at", "post_preview")

    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of reports themselves
        return False

    fieldsets = (
        ("Report Information", {
            "fields": ("reporter", "reported_post", "reason", "description")
        }),
        ("Post Preview", {
            "fields": ("post_preview",)
        }),
        ("Status", {
            "fields": ("status", "reviewed_by", "reviewed_at")
        }),
        ("Timestamps", {
            "fields": ("created_at",)
        }),
    )

    def reported_post_info(self, obj):
        return f"Post #{obj.reported_post.id} by {obj.reported_post.user.username}"
    reported_post_info.short_description = "Reported Post"

    def post_preview(self, obj):
        post = obj.reported_post
        html = f"""
        <div style="border: 1px solid #ddd; padding: 15px; border-radius: 5px; max-width: 600px;">
            <h3 style="margin-top: 0;">Post #{post.id}</h3>
            <p><strong>Posted by:</strong> {post.user.username}</p>
            {f'<p><strong>Item:</strong> {post.item}</p>' if post.item else ''}
            {f'<p><strong>Caption:</strong> {post.caption}</p>' if post.caption else ''}
            {f'<p><strong>Size:</strong> {post.clothing_size}</p>' if post.clothing_size else ''}
            {f'<p><strong>Gender:</strong> {post.gender}</p>' if post.gender else ''}
            {f'<p><strong>Condition:</strong> {post.condition}</p>' if post.condition else ''}
            {f'<p><strong>Price:</strong> ${post.price}</p>' if post.price else ''}
            {f'<p><strong>Pickup Address:</strong> {post.pickup_address}</p>' if post.pickup_address else ''}
            <p><strong>Image:</strong></p>
            <img src="{post.image_url()}" style="max-width: 400px; border-radius: 5px;" />
        </div>
        """
        return format_html(html)
    post_preview.short_description = "Post Details"

    def status_badge(self, obj):
        colors = {
            'PENDING': '#ffc107',
            'RESOLVED': '#28a745',
            'DISMISSED': '#6c757d',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background:{}; color:white; padding:4px 8px; border-radius:4px; font-weight:bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = "Status"

    actions = ['delete_reported_posts', 'mark_as_dismissed']

    def delete_reported_posts(self, request, queryset):
        from django.utils import timezone
        count = 0
        for report in queryset:
            if report.reported_post:
                # Update report status BEFORE deleting the post
                report.status = 'RESOLVED'
                report.reviewed_by = request.user
                report.reviewed_at = timezone.now()
                report.save()
                # Now delete the post
                report.reported_post.delete()
                count += 1
        self.message_user(request, f"{count} post(s) have been deleted and reports marked as resolved.")
    delete_reported_posts.short_description = "Delete reported posts and mark as Resolved"

    def mark_as_dismissed(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='DISMISSED', reviewed_by=request.user, reviewed_at=timezone.now())
    mark_as_dismissed.short_description = "Mark selected reports as Dismissed"

