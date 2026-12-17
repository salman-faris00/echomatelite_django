from django.contrib import admin
from .models import Profile, Post


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'display_name', 'location')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('author', 'media_type', 'created_at')
    list_filter = ('media_type', 'created_at')
