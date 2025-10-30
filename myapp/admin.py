from django.contrib import admin
from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user_a", "user_b", "created_at", "updated_at")
    search_fields = ("user_a__username", "user_b__username")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "sender", "recipient", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("sender__username", "recipient__username", "body")

