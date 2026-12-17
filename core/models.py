import re
from urllib.parse import parse_qs, urlsplit

from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


def get_youtube_embed_url(url):
    if not url:
        return ''

    try:
        parsed_url = urlsplit(url)
    except ValueError:
        return ''

    if parsed_url.scheme.lower() not in {'http', 'https'}:
        return ''

    hostname = (parsed_url.hostname or '').lower()
    video_id = ''
    if hostname in {'youtu.be', 'www.youtu.be'}:
        video_id = parsed_url.path.strip('/').split('/')[0]
    elif hostname in {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtube-nocookie.com'}:
        if parsed_url.path.rstrip('/') == '/watch':
            video_id = parse_qs(parsed_url.query).get('v', [''])[0]
        else:
            path_parts = parsed_url.path.strip('/').split('/')
            if len(path_parts) == 2 and path_parts[0] in {'embed', 'live', 'shorts'}:
                video_id = path_parts[1]

    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        return ''
    return f'https://www.youtube-nocookie.com/embed/{video_id}'


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    following = models.ManyToManyField(User, blank=True, related_name='followed_by_profiles')
    display_name = models.CharField(max_length=80, blank=True)
    bio = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=80, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def __str__(self):
        return self.display_name or self.user.username


@receiver(post_save, sender=User)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, display_name=instance.username)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()


class Post(models.Model):
    MEDIA_CHOICES = [
        ('none', 'None'),
        ('image', 'Image'),
        ('video', 'Video'),
    ]

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    content = models.TextField(max_length=280, blank=True)
    media_file = models.FileField(upload_to='posts/', blank=True, null=True)
    media_url = models.URLField(blank=True, null=True)
    media_type = models.CharField(max_length=10, choices=MEDIA_CHOICES, default='none')
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def active_media_src(self):
        if self.media_file:
            return self.media_file.url
        return self.media_url or ''

    @property
    def youtube_embed_url(self):
        return get_youtube_embed_url(self.media_url)

    def __str__(self):
        return f"{self.author.username}: {self.content[:30]}"
