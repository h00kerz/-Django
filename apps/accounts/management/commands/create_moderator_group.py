from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth import get_user_model
from apps.news.models import News, Comment, Category, Reaction, ModerationLog


class Command(BaseCommand):
    help = 'Создает группу "Модератор" и назначает права'

    def handle(self, *args, **options):
        moderator_group, created = Group.objects.get_or_create(name='Модератор')

        if created:
            self.stdout.write(self.style.SUCCESS('Группа "Модератор" создана'))
        else:
            self.stdout.write(self.style.WARNING('Группа "Модератор" уже существует'))

        permissions = []

        news_ct = ContentType.objects.get_for_model(News)
        news_perms = [
            'view_news',
            'change_news',
            'delete_news',
            'add_news',
        ]
        for perm in news_perms:
            try:
                permissions.append(Permission.objects.get(content_type=news_ct, codename=perm))
            except Permission.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Право {perm} не найдено'))


        comment_ct = ContentType.objects.get_for_model(Comment)
        comment_perms = [
            'view_comment',
            'delete_comment',
            'add_comment',
            'change_comment',
        ]
        for perm in comment_perms:
            try:
                permissions.append(Permission.objects.get(content_type=comment_ct, codename=perm))
            except Permission.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Право {perm} не найдено'))


        category_ct = ContentType.objects.get_for_model(Category)
        category_perms = [
            'view_category',
        ]
        for perm in category_perms:
            try:
                permissions.append(Permission.objects.get(content_type=category_ct, codename=perm))
            except Permission.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Право {perm} не найдено'))


        log_ct = ContentType.objects.get_for_model(ModerationLog)
        log_perms = [
            'view_moderationlog',
        ]
        for perm in log_perms:
            try:
                permissions.append(Permission.objects.get(content_type=log_ct, codename=perm))
            except Permission.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Право {perm} не найдено'))


        User = get_user_model()
        user_ct = ContentType.objects.get_for_model(User)
        user_perms = [
            'view_user',
            'change_user',
        ]
        for perm in user_perms:
            try:
                permissions.append(Permission.objects.get(content_type=user_ct, codename=perm))
            except Permission.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Право {perm} не найдено'))


        moderator_group.permissions.set(permissions)

        self.stdout.write(self.style.SUCCESS(f'Добавлено {len(permissions)} прав для группы "Модератор"'))


        self.stdout.write('\nСписок прав модератора:')
        for perm in moderator_group.permissions.all().order_by('content_type__app_label', 'codename'):
            self.stdout.write(f'  - {perm.content_type.app_label}.{perm.codename}: {perm.name}')