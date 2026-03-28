from django.contrib import admin
from .models import Category, News, Comment, Reaction, ModerationLog


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'id']
    list_display_links = ['name']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['name']


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'author', 'status', 'published_at', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['title', 'content']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'published_at'
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'slug', 'content', 'image', 'category', 'author')
        }),
        ('Статус и даты', {
            'fields': ('status', 'published_at', 'created_at', 'updated_at')
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        if request.user.groups.filter(name='Модератор').exists():
            return qs
        return qs.filter(author=request.user)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'news', 'status', 'created_at', 'is_deleted']
    list_filter = ['status', 'is_deleted', 'created_at']
    search_fields = ['user__username', 'content']
    list_editable = ['status']
    actions = ['approve_comments', 'reject_comments']

    def approve_comments(self, request, queryset):
        updated = queryset.update(status='approved')
        self.message_user(request, f'{updated} комментариев одобрено')

    approve_comments.short_description = 'Одобрить выбранные комментарии'

    def reject_comments(self, request, queryset):
        updated = queryset.update(status='rejected')
        self.message_user(request, f'{updated} комментариев отклонено')

    reject_comments.short_description = 'Отклонить выбранные комментарии'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        if request.user.groups.filter(name='Модератор').exists():
            return qs
        return qs.filter(user=request.user)


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'news', 'comment', 'value', 'created_at']
    list_filter = ['value', 'created_at']
    search_fields = ['user__username']


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ['moderator', 'news', 'action', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['moderator__username', 'news__title']
    readonly_fields = ['moderator', 'news', 'action', 'reason', 'created_at']