from pathlib import PurePath
from urllib.parse import urlsplit

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from .models import Profile, Post


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email']


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['display_name', 'bio', 'location', 'avatar']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and avatar.size > 5 * 1024 * 1024:
            raise ValidationError('Profile pictures must be 5 MB or smaller.')
        return avatar


class PostForm(forms.ModelForm):
    max_media_size = 10 * 1024 * 1024
    image_formats = {
        '.gif': 'GIF',
        '.jpeg': 'JPEG',
        '.jpg': 'JPEG',
        '.png': 'PNG',
        '.webp': 'WEBP',
    }
    video_extensions = {'.mov', '.mp4', '.webm'}

    class Meta:
        model = Post
        fields = ['content', 'media_file', 'media_url']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 3,
                'maxlength': 280,
                'placeholder': "What's happening? Share a thought, photo, or video..."
            }),
        }

    def clean_media_file(self):
        media_file = self.cleaned_data.get('media_file')
        if not media_file:
            return media_file

        if media_file.size > self.max_media_size:
            raise ValidationError('Media files must be 10 MB or smaller.')

        extension = PurePath(media_file.name).suffix.lower()
        if extension in self.video_extensions:
            return media_file

        expected_format = self.image_formats.get(extension)
        if expected_format is None:
            raise ValidationError('Choose a JPG, PNG, GIF, WebP, MP4, WebM, or MOV file.')

        try:
            image = Image.open(media_file)
            if image.format != expected_format or image.width * image.height > 40_000_000:
                raise ValidationError('Choose a valid image with a supported format and size.')
            image.verify()
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
            raise ValidationError('The selected image could not be read.') from None
        finally:
            media_file.seek(0)

        return media_file

    def clean_media_url(self):
        media_url = (self.cleaned_data.get('media_url') or '').strip()
        if media_url and urlsplit(media_url).scheme.lower() not in {'http', 'https'}:
            raise ValidationError('Media URLs must use HTTP or HTTPS.')
        return media_url

    def clean(self):
        cleaned_data = super().clean()
        content = (cleaned_data.get('content') or '').strip()
        media_file = cleaned_data.get('media_file')
        media_url = (cleaned_data.get('media_url') or '').strip()

        if media_file and media_url:
            self.add_error('media_url', 'Choose either an uploaded file or a media URL, not both.')
        if not content and not media_file and not media_url:
            raise forms.ValidationError("Please enter text or attach an image/video.")
        return cleaned_data
