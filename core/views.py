from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import Post, get_youtube_embed_url
from .forms import SignUpForm, ProfileForm, PostForm


def detect_media_type(file_obj, url_str):
    if file_obj:
        content_type = getattr(file_obj, 'content_type', '')
        if content_type.startswith('video/') or file_obj.name.lower().endswith(('.mp4', '.webm', '.mov')):
            return 'video'
        return 'image'
    if url_str:
        if get_youtube_embed_url(url_str):
            return 'video'
        lower = url_str.lower()
        if any(ext in lower for ext in ['.mp4', '.webm', '.mov']):
            return 'video'
        return 'image'
    return 'none'


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('feed')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('feed')
    else:
        form = SignUpForm()
    return render(request, 'core/signup.html', {'form': form})


@login_required
def feed_view(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.media_type = detect_media_type(post.media_file, post.media_url)
            post.save()
            return redirect('feed')
    else:
        form = PostForm()

    feed_mode = 'following' if request.GET.get('feed') == 'following' else 'global'
    following_ids = set(request.user.profile.following.values_list('id', flat=True))
    posts_qs = Post.objects.select_related('author', 'author__profile').prefetch_related('likes')
    if feed_mode == 'following':
        posts_qs = posts_qs.filter(author_id__in=following_ids)

    paginator = Paginator(posts_qs, 5)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'core/feed.html', {
        'form': form,
        'page_obj': page_obj,
        'feed_mode': feed_mode,
        'following_ids': following_ids,
    })


@login_required
@require_POST
def toggle_follow_view(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user != request.user:
        following = request.user.profile.following
        if following.filter(id=target_user.id).exists():
            following.remove(target_user)
        else:
            following.add(target_user)

    feed_url = reverse('feed')
    if request.POST.get('feed') == 'following':
        feed_url = f'{feed_url}?feed=following'
    return redirect(feed_url)


@login_required
@require_POST
def toggle_like_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    liked = post.likes.filter(id=request.user.id).exists()
    if liked:
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'liked': liked,
            'likes_count': post.likes.count(),
        })

    return redirect(request.META.get('HTTP_REFERER', 'feed'))


@login_required
def delete_post_view(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id, author=request.user)
        post.delete()
    return redirect('feed')


@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile)

    user_posts = request.user.posts.all()
    return render(request, 'core/profile.html', {
        'form': form,
        'user_posts': user_posts,
    })
