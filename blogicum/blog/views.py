from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone
from django.core.paginator import Paginator
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.contrib.auth.models import User
from django.db.models import Count

from .models import Category, Post, Comment
from .forms import PostForm, CommentForm, ProfileForm


def paginate(request, queryset):
    paginator = Paginator(queryset, settings.POSTS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def published_posts():
    return Post.objects.select_related(
        'category', 'location', 'author'
    ).filter(
        is_published=True,
        category__is_published=True,
        pub_date__lte=timezone.now()
    )


def index(request):
    post_list = (
        published_posts()
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )
    page_obj = paginate(request, post_list)
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if not post.is_published and request.user != post.author:
        post = get_object_or_404(published_posts(), pk=post_id)

    form = CommentForm()
    comments = post.comments.all().order_by('created_at')
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': comments,
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    post_list = published_posts().filter(
        category=category
    ).order_by('-pub_date')
    page_obj = paginate(request, post_list)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_obj,
    })


def profile(request, username):
    user = get_object_or_404(User, username=username)
    posts = (
        Post.objects
        .filter(author=user)
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )
    page_obj = paginate(request, posts)
    return render(request, 'blog/profile.html', {
        'profile': user,
        'page_obj': page_obj,
    })


@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect(
                'blog:profile',
                username=request.user.username,
            )
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def post_create(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        raw_pub_date = request.POST.get('pub_date', '')
        if not post.pub_date:
            post.pub_date = timezone.now()
        elif 'T' in raw_pub_date and post.pub_date < timezone.now():
            form.add_error(
                'pub_date',
                'Дата публикации не может быть в прошлом.',
            )
            return render(request, 'blog/create.html', {'form': form})
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_edit(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    old_pub_date = post.pub_date
    was_published = post.is_published
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if form.is_valid():
        edited = form.save(commit=False)
        raw_pub_date = request.POST.get('pub_date', '')
        if not edited.pub_date:
            edited.pub_date = old_pub_date
        elif (
            'T' in raw_pub_date
            and edited.pub_date < timezone.now()
            and edited.pub_date != old_pub_date
        ):
            form.add_error(
                'pub_date',
                'Дата публикации не может быть в прошлом.',
            )
            return render(request, 'blog/create.html', {'form': form})
        if not was_published and edited.is_published:
            edited.pub_date = timezone.now()
        edited.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': None, 'post': post})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if not post.is_published or not post.category.is_published:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})


class RegisterView(CreateView):
    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('login')


register = RegisterView.as_view()
