from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .forms import PostForm
from .models import Post, get_youtube_embed_url
from .views import detect_media_type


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


class YouTubeMediaTests(TestCase):
    embed_url = 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'

    def test_recognizes_supported_youtube_url_formats(self):
        urls = [
            'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            'https://youtu.be/dQw4w9WgXcQ',
            'https://youtube.com/shorts/dQw4w9WgXcQ',
            'https://youtube.com/live/dQw4w9WgXcQ',
            'https://youtube.com/embed/dQw4w9WgXcQ',
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(get_youtube_embed_url(url), self.embed_url)

    def test_rejects_untrusted_hosts_and_invalid_video_ids(self):
        self.assertEqual(
            get_youtube_embed_url('https://youtube.com.example.org/watch?v=dQw4w9WgXcQ'),
            '',
        )
        self.assertEqual(get_youtube_embed_url('https://youtu.be/short'), '')

    def test_classifies_youtube_url_as_video(self):
        self.assertEqual(
            detect_media_type(None, 'https://youtu.be/dQw4w9WgXcQ'),
            'video',
        )

    def test_feed_renders_youtube_as_an_embed(self):
        user = User.objects.create_user(username='youtube_user', password='test-password')
        Post.objects.create(
            author=user,
            content='Watch this',
            media_url='https://youtu.be/dQw4w9WgXcQ',
            media_type='video',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('feed'))

        self.assertContains(response, f'<iframe src="{self.embed_url}"', html=False)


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


class LikeInteractionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='liker', password='test-password')
        self.post = Post.objects.create(author=self.user, content='Like this post')
        self.client.force_login(self.user)

    def test_ajax_like_and_unlike_return_updated_state(self):
        url = reverse('toggle_like', args=[self.post.id])

        liked_response = self.client.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(liked_response.status_code, 200)
        self.assertEqual(liked_response.json(), {'liked': True, 'likes_count': 1})

        unliked_response = self.client.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(unliked_response.status_code, 200)
        self.assertEqual(unliked_response.json(), {'liked': False, 'likes_count': 0})

    def test_regular_post_keeps_redirect_fallback(self):
        response = self.client.post(reverse('toggle_like', args=[self.post.id]))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.post.likes.filter(id=self.user.id).exists())