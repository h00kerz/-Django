from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="URL")

    class Meta:
        app_label = 'news'
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name


class Reaction(models.Model):
    LIKE = 1
    DISLIKE = -1
    REACTION_TYPES = [
        (LIKE, 'Нравится'),
        (DISLIKE, 'Не нравится'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reactions'
    )
    news = models.ForeignKey(
        'News',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reactions'
    )
    comment = models.ForeignKey(
        'Comment',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reactions'
    )
    value = models.SmallIntegerField(choices=REACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'news'
        verbose_name = "Реакция"
        verbose_name_plural = "Реакции"
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'news'],
                name='unique_user_news_reaction'
            ),
            models.UniqueConstraint(
                fields=['user', 'comment'],
                name='unique_user_comment_reaction'
            ),
        ]

    def __str__(self):
        target = self.news if self.news else self.comment
        return f"{self.get_value_display()} от {self.user.username}"


class News(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PUBLISHED = 'published'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'На модерации'),
        (STATUS_PUBLISHED, 'Опубликовано'),
        (STATUS_REJECTED, 'Отклонено'),
    ]

    title = models.CharField(max_length=255, verbose_name="Заголовок")
    slug = models.SlugField(max_length=255, unique=True, blank=True, verbose_name="URL")
    content = models.TextField(verbose_name="Текст новости")
    image = models.ImageField(upload_to='news/%Y/%m/', blank=True, null=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='news'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='news'
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING
    )
    published_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'news'
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        ordering = ['-published_at']
        indexes = [
            models.Index(fields=['status', '-published_at']),
            models.Index(fields=['category', 'status']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:250]
            self.slug = base_slug

            counter = 1
            while News.objects.filter(slug=self.slug).exists():
                if len(base_slug) + len(str(counter)) + 1 > 255:
                    base_slug = base_slug[:255 - len(str(counter)) - 1]
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.slug:
            return f'/news/{self.slug}/'
        return '#'

    def __str__(self):
        return self.title

    def get_likes_count(self):
        """Получить количество лайков"""
        return self.reactions.filter(value=Reaction.LIKE).count()

    def get_dislikes_count(self):
        """Получить количество дизлайков"""
        return self.reactions.filter(value=Reaction.DISLIKE).count()

    def get_user_reaction(self, user):
        """Получить реакцию пользователя на новость"""
        if user.is_authenticated:
            try:
                return self.reactions.get(user=user).value
            except self.reactions.model.DoesNotExist:
                return None
        return None


class Comment(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'На модерации'),
        (STATUS_APPROVED, 'Одобрен'),
        (STATUS_REJECTED, 'Отклонен'),
    ]

    news = models.ForeignKey(News, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    content = models.TextField(max_length=2000, verbose_name="Текст комментария")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    moderation_reason = models.TextField(blank=True, verbose_name="Причина отклонения")
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'news'
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        indexes = [models.Index(fields=['news', '-created_at']), models.Index(fields=['status'])]

    def __str__(self):
        return f"Комментарий {self.user.username} к {self.news.title}"

    def soft_delete(self):
        self.is_deleted = True
        self.content = ""
        self.save()

class ModerationLog(models.Model):
    moderator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='moderation_actions'
    )
    news = models.ForeignKey(
        News,
        on_delete=models.CASCADE,
        related_name='moderation_logs'
    )
    action = models.CharField(max_length=50, verbose_name="Действие")
    reason = models.TextField(blank=True, verbose_name="Причина")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'news'
        verbose_name = "Лог модерации"
        verbose_name_plural = "Логи модерации"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.moderator} - {self.action} - {self.news.title}"