from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.db.models import F, Q
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required

from . import forms
from .models import Category, Post, Tag

def post_list(request):
    category_query = request.GET.get('category')
    tag_query = request.GET.get('tag')
    search_query = request.GET.get('q')

    posts = Post.objects.select_related('author', 'category').prefetch_related('tag')

    if category_query:
        posts = posts.filter(category__name=category_query)
    if tag_query:
        posts = posts.filter(tag__name=tag_query)
    if search_query:
        posts = posts.filter(
            Q(title__icontains=search_query) |
            Q(content__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(tag__name__icontains=search_query)
        ).distinct()

    paginator = Paginator(posts, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'search_query': search_query or '',
        'category_query': category_query or '',
        'tag_query': tag_query or '',
    }
    return render(request, 'blog/post_list.html', context)

@login_required
def post_create(request):
    if request.method == 'POST':
        form = forms.PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            messages.success(request, 'Your post has been published.')
            return redirect('post_details', id=post.id)
    else:
        form = forms.PostForm()

    return render(request, 'blog/post_create.html', {'form': form, 'form_title': 'Create Post'})

@login_required
def post_update(request, id):
    post = get_object_or_404(Post, id=id)
    if post.author_id != request.user.id:
        return HttpResponseForbidden('You can only edit your own posts.')

    if request.method == 'POST':
        form = forms.PostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your post has been updated.')
            return redirect('post_details', id=post.id)
    else:
        form = forms.PostForm(instance=post)

    return render(request, 'blog/post_create.html', {'form': form, 'form_title': 'Edit Post'})

@login_required
def post_delete(request, id):
    post = get_object_or_404(Post, id=id)
    if post.author_id != request.user.id:
        return HttpResponseForbidden('You can only delete your own posts.')

    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Your post has been deleted.')
        return redirect('post_list')

    return render(request, 'blog/post_confirm_delete.html', {'post': post})

def post_details(request, id):
    post = get_object_or_404(
        Post.objects.select_related('author', 'category').prefetch_related('tag'),
        id=id,
    )

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'Please log in to comment.')
            return redirect('login')

        form = forms.CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.user = request.user
            comment.post = post
            comment.save()
            messages.success(request, 'Your comment has been added.')
            return redirect('post_details', id=post.id)
    else:
        form = forms.CommentForm()

    Post.objects.filter(pk=post.pk).update(view_count=F('view_count') + 1)
    post.refresh_from_db(fields=['view_count'])

    comments = post.comment_set.select_related('user').all()
    is_liked = (
        request.user.is_authenticated and
        post.liked_users.filter(id=request.user.id).exists()
    )
    like_count = post.liked_users.count()

    context = {
        'post': post,
        'comments': comments,
        'is_liked': is_liked,
        'like_count': like_count,
        'comment_form': form,
        'can_edit': request.user.is_authenticated and post.author_id == request.user.id,
    }

    return render(request, 'blog/post_details.html', context)

@require_POST
@login_required
def like_post(request, id):
    post = get_object_or_404(Post, id=id)

    if post.liked_users.filter(id=request.user.id).exists():
        post.liked_users.remove(request.user)
    else:
        post.liked_users.add(request.user)

    return redirect('post_details', id=post.id)

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('post_list')
    else:
        form = UserCreationForm()

    return render(request, 'user/signup.html', {'form': form})

@login_required
def profile_view(request):
    section = request.GET.get('section', 'profile')
    context = {'section': section}

    if section == 'posts':
        context['posts'] = request.user.posts.all()

    elif section == 'update':
        if request.method == 'POST':
            form = forms.UpdateProfileForm(request.POST, instance=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, 'Your profile has been updated.')
                return redirect('/profile/?section=update')
        else:
            form = forms.UpdateProfileForm(instance=request.user)

        context['form'] = form

    return render(request, 'user/profile.html', context)
