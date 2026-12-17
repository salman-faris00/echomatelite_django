from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .forms import PostForm
from .models import Post


class PostMediaValidationTests(TestCase):
    def make_png(self):
        image = Image.new('RGB', (1, 1))
        image_data = BytesIO()
        image.save(image_data, format='PNG')
        return SimpleUploadedFile('photo.png', image_data.getvalue(), content_type='image/png')

    def test_accepts_valid_image_upload(self):
        form = PostForm(data={'content': 'A photo'}, files={'media_file': self.make_png()})

        self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_unsupported_upload_type(self):
        upload = SimpleUploadedFile('document.pdf', b'not a media file', content_type='application/pdf')
        form = PostForm(data={'content': 'An attachment'}, files={'media_file': upload})

        self.assertFalse(form.is_valid())
        self.assertIn('media_file', form.errors)

    def test_rejects_uploads_over_size_limit(self):
        upload = SimpleUploadedFile(
            'video.mp4',
            b'x' * (PostForm.max_media_size + 1),
            content_type='video/mp4',
        )
        form = PostForm(data={'content': 'A video'}, files={'media_file': upload})

        self.assertFalse(form.is_valid())
        self.assertIn('media_file', form.errors)

    def test_rejects_non_http_media_urls(self):
        form = PostForm(data={'content': 'A link', 'media_url': 'ftp://example.com/photo.png'})

        self.assertFalse(form.is_valid())
        self.assertIn('media_url', form.errors)


class FollowingFeedTests(TestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username='viewer', password='test-password')
        self.followed = User.objects.create_user(username='followed', password='test-password')
        self.other = User.objects.create_user(username='other', password='test-password')
        self.followed_post = Post.objects.create(author=self.followed, content='Followed post')
        Post.objects.create(author=self.other, content='Other post')
        self.client.force_login(self.viewer)

    def test_follow_toggle_adds_and_removes_user(self):
        response = self.client.post(reverse('toggle_follow', args=[self.followed.id]))
        self.assertRedirects(response, reverse('feed'))
        self.assertTrue(self.viewer.profile.following.filter(id=self.followed.id).exists())

        self.client.post(reverse('toggle_follow', args=[self.followed.id]))
        self.assertFalse(self.viewer.profile.following.filter(id=self.followed.id).exists())

    def test_following_feed_only_shows_followed_posts(self):
        self.viewer.profile.following.add(self.followed)

        response = self.client.get(reverse('feed'), {'feed': 'following'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['page_obj'].object_list), [self.followed_post])