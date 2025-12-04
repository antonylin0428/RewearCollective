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
            'REVIEWED': '#17a2b8',
            'RESOLVED': '#28a745',
            'DISMISSED': '#6c757d',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background:{}; color:white; padding:4px 8px; border-radius:4px; font-weight:bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = "Status"

    actions = ['mark_as_reviewed', 'mark_as_resolved', 'mark_as_dismissed']

    def mark_as_reviewed(self, request, queryset):
        queryset.update(status='REVIEWED', reviewed_by=request.user)
    mark_as_reviewed.short_description = "Mark selected reports as Reviewed"

    def mark_as_resolved(self, request, queryset):
        queryset.update(status='RESOLVED', reviewed_by=request.user)
    mark_as_resolved.short_description = "Mark selected reports as Resolved"

    def mark_as_dismissed(self, request, queryset):
        queryset.update(status='DISMISSED', reviewed_by=request.user)
    mark_as_dismissed.short_description = "Mark selected reports as Dismissed"


@admin.register(PostReport)
class PostReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reporter", "reported_post_info", "reason", "status_badge", "created_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("reporter__username", "reported_post__user__username", "description")
    readonly_fields = ("created_at", "reviewed_at")

    fieldsets = (
        ("Report Information", {
            "fields": ("reporter", "reported_post", "reason", "description")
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

    def status_badge(self, obj):
        colors = {
            'PENDING': '#ffc107',
            'REVIEWED': '#17a2b8',
            'RESOLVED': '#28a745',
            'DISMISSED': '#6c757d',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background:{}; color:white; padding:4px 8px; border-radius:4px; font-weight:bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = "Status"

    actions = ['mark_as_reviewed', 'mark_as_resolved', 'mark_as_dismissed']

    def mark_as_reviewed(self, request, queryset):
        queryset.update(status='REVIEWED', reviewed_by=request.user)
    mark_as_reviewed.short_description = "Mark selected reports as Reviewed"

    def mark_as_resolved(self, request, queryset):
        queryset.update(status='RESOLVED', reviewed_by=request.user)
    mark_as_resolved.short_description = "Mark selected reports as Resolved"

    def mark_as_dismissed(self, request, queryset):
        queryset.update(status='DISMISSED', reviewed_by=request.user)
    mark_as_dismissed.short_description = "Mark selected reports as Dismissed"

