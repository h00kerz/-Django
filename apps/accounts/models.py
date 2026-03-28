from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    is_blocked = models.BooleanField(default=False, verbose_name="Заблокирован")
    avatar = models.ImageField(
        upload_to='avatars/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Аватар"
    )
    display_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Отображаемое имя"
    )

    class Meta:
        app_label = 'accounts'
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def can_comment(self):
        return not self.is_blocked

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return '/static/img/default-avatar.png'

    def get_display_name(self):
        return self.display_name if self.display_name else self.username

    def __str__(self):
        return self.get_display_name()