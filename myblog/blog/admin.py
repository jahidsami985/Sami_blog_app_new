from django.contrib import admin

from .models import Category, Comment, Post, Tag


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at', 'author')
    search_fields = ('title', 'content', 'author__username')


admin.site.register(Category)
admin.site.register(Tag)
admin.site.register(Comment)
