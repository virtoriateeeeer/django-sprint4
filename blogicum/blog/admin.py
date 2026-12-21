from django.contrib import admin
from django.conf import settings
from django.utils.html import format_html

from .models import Category, Location, Post, Comment


@admin.action(description='Снять с публикации')
def unpublish(modeladmin, request, queryset):
    queryset.update(is_published=False)


@admin.action(description='Опубликовать')
def publish(modeladmin, request, queryset):
    queryset.update(is_published=True)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'is_published', 'created_at')
    list_editable = ('is_published',)
    search_fields = ('title', 'slug')
    list_filter = ('is_published',)
    actions = [publish, unpublish]
    list_per_page = settings.POSTS_PER_PAGE


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_published', 'created_at')
    list_editable = ('is_published',)
    search_fields = ('name',)
    list_filter = ('is_published',)
    actions = [publish, unpublish]
    list_per_page = settings.POSTS_PER_PAGE


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'short_text',
        'pub_date',
        'author',
        'category',
        'location',
        'is_published',
        'created_at',
    )
    list_editable = ('category', 'location', 'is_published')
    search_fields = ('title', 'text')
    list_filter = ('is_published', 'category', 'location')
    actions = [publish, unpublish]
    list_per_page = settings.POSTS_PER_PAGE

    @admin.display(description='Текст')
    def short_text(self, obj):
        text = obj.text or ''
        lines = text.splitlines()
        if len(lines) > 4:
            short = '\n'.join(lines[:4]) + '…'
        elif len(text) > 200:
            short = text[:200] + '…'
        else:
            short = text
        return format_html(
            '<div style="white-space: pre-line; '
            'max-height: 6em; overflow: hidden;">{}</div>',
            short,
        )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('post', 'author', 'text', 'created_at')
    search_fields = ('text', 'author__username', 'post__title')
    list_filter = ('created_at', 'author')
    list_per_page = settings.POSTS_PER_PAGE
