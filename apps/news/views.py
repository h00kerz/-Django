from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, Http404
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.template.loader import render_to_string
from django.db.models import Q
from .models import News, Category, Comment, Reaction, ModerationLog
from .forms import NewsProposeForm, CommentForm
from .utils import contains_bad_words


class HomeView(ListView):
    model = News
    template_name = 'news/home.html'
    context_object_name = 'news_list'
    paginate_by = 12

    def get_queryset(self):
        return News.objects.filter(status='published').select_related('category', 'author')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context

class SearchView(ListView):
    model = News
    template_name = 'news/search_results.html'
    context_object_name = 'news_list'
    paginate_by = 12

    def get_queryset(self):
        query = self.request.GET.get('q', '').strip()
        if query:
            return News.objects.filter(
                Q(title__icontains=query) | Q(content__icontains=query),
                status=News.STATUS_PUBLISHED
            ).select_related('category', 'author').distinct()
        return News.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '').strip()
        context['categories'] = Category.objects.all()
        context['total_results'] = self.get_queryset().count()
        return context

class CategoryCreateView(PermissionRequiredMixin, CreateView):
    model = Category
    fields = ['name', 'slug']
    template_name = 'news/category_form.html'
    success_url = '/moderation/categories/'
    permission_required = 'news.add_category'
    raise_exception = True

    def form_valid(self, form):
        messages.success(self.request, 'Категория успешно создана!')
        return super().form_valid(form)


class CategoryListView(PermissionRequiredMixin, ListView):
    model = Category
    template_name = 'news/category_list.html'
    context_object_name = 'categories'
    permission_required = 'news.view_category'
    raise_exception = True


class CategoryDeleteView(PermissionRequiredMixin, DeleteView):
    model = Category
    template_name = 'news/category_confirm_delete.html'
    success_url = '/moderation/categories/'
    permission_required = 'news.delete_category'
    raise_exception = True

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Категория удалена')
        return super().delete(request, *args, **kwargs)


class CategoryNewsView(ListView):
    model = News
    template_name = 'news/home.html'
    context_object_name = 'news_list'
    paginate_by = 12

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs['slug'])
        return News.objects.filter(
            category=self.category,
            status='published'
        ).select_related('category', 'author')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['current_category'] = self.category
        return context


class ProposeNewsView(LoginRequiredMixin, CreateView):
    model = News
    form_class = NewsProposeForm
    template_name = 'news/propose_news.html'
    success_url = '/'

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.status = News.STATUS_PENDING
        messages.success(self.request, 'Ваша новость отправлена на модерацию!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


class AddCommentView(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = CommentForm
    http_method_names = ['post']

    def form_valid(self, form):
        news = get_object_or_404(News, slug=self.kwargs['slug'])
        form.instance.news = news
        form.instance.user = self.request.user
        form.instance.parent_id = self.request.POST.get('parent_id')

        if self.request.user.is_blocked:
            return HttpResponse('<div class="alert alert-danger">Вы заблокированы</div>', status=403)

        comment_content = form.cleaned_data['content']

        if contains_bad_words(comment_content):
            form.instance.status = Comment.STATUS_REJECTED
            form.instance.moderation_reason = "Содержит запрещенные слова"
            form.save()
            html = '<div class="alert alert-danger">❌ Комментарий содержит запрещенные слова и не был опубликован</div>'
            return HttpResponse(html)

        if self.request.user.is_staff:
            form.instance.status = Comment.STATUS_APPROVED
            comment = form.save()

            if self.request.headers.get('HX-Request'):
                html = render_to_string(
                    'news/comment_item_with_replies.html',
                    {'comment': comment, 'user': self.request.user},
                    request=self.request
                )
                return HttpResponse(html)
            return redirect(f'/news/{news.slug}/')
        else:
            form.instance.status = Comment.STATUS_PENDING
            comment = form.save()
            html = '<div class="alert alert-info">⏳ Комментарий отправлен на модерацию. Он появится после проверки.</div>'
            return HttpResponse(html)

    def form_invalid(self, form):
        if self.request.headers.get('HX-Request'):
            return HttpResponse('<div class="alert alert-danger">Ошибка при добавлении комментария</div>', status=400)
        return super().form_invalid(form)

    def get_success_url(self):
        return f'/news/{self.kwargs["slug"]}/'


class CommentModerationQueueView(PermissionRequiredMixin, ListView):
    model = Comment
    template_name = 'news/comment_moderation_queue.html'
    context_object_name = 'comments'
    paginate_by = 20
    permission_required = 'news.change_comment'
    raise_exception = True
    ordering = ['-created_at']

    def get_queryset(self):
        return Comment.objects.filter(
            status=Comment.STATUS_PENDING,
            parent__isnull=True
        ).select_related('user', 'news').order_by('-created_at')


class ModerateCommentView(PermissionRequiredMixin, UpdateView):
    model = Comment
    fields = ['status', 'moderation_reason']
    template_name = 'news/moderate_comment.html'
    success_url = '/moderation/comments/'
    permission_required = 'news.change_comment'
    raise_exception = True

    def form_valid(self, form):
        comment = form.save()
        if comment.status == Comment.STATUS_APPROVED:
            messages.success(self.request, 'Комментарий одобрен')
        else:
            messages.warning(self.request, 'Комментарий отклонен')
        return super().form_valid(form)


class AddReactionView(LoginRequiredMixin, CreateView):
    model = Reaction
    fields = ['value']

    def post(self, request, *args, **kwargs):
        news_id = request.POST.get('news_id')
        comment_id = request.POST.get('comment_id')
        value = int(request.POST.get('value'))
        user_reaction = None

        if request.user.is_blocked:
            return JsonResponse({'error': 'Вы заблокированы'}, status=403)

        if news_id:
            news = get_object_or_404(News, id=news_id)
            reaction, created = Reaction.objects.get_or_create(
                user=request.user,
                news=news,
                defaults={'value': value}
            )
            if not created:
                if reaction.value == value:
                    reaction.delete()
                    user_reaction = None
                else:
                    reaction.value = value
                    reaction.save()
                    user_reaction = value
            else:
                user_reaction = value

            likes = news.reactions.filter(value=Reaction.LIKE).count()
            dislikes = news.reactions.filter(value=Reaction.DISLIKE).count()

        elif comment_id:
            comment = get_object_or_404(Comment, id=comment_id)
            reaction, created = Reaction.objects.get_or_create(
                user=request.user,
                comment=comment,
                defaults={'value': value}
            )
            if not created:
                if reaction.value == value:
                    reaction.delete()
                    user_reaction = None
                else:
                    reaction.value = value
                    reaction.save()
                    user_reaction = value
            else:
                user_reaction = value

            likes = comment.reactions.filter(value=Reaction.LIKE).count()
            dislikes = comment.reactions.filter(value=Reaction.DISLIKE).count()
        else:
            return JsonResponse({'error': 'Не указан объект реакции'}, status=400)

        return JsonResponse({
            'likes': likes,
            'dislikes': dislikes,
            'user_reaction': user_reaction
        })


class NewsDetailView(DetailView):
    model = News
    template_name = 'news/news_detail.html'
    context_object_name = 'news'

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return News.objects.filter(status=News.STATUS_PUBLISHED)
        if self.request.user.is_staff:
            return News.objects.all()
        return News.objects.filter(
            Q(status=News.STATUS_PUBLISHED) | Q(author=self.request.user)
        )

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.status != News.STATUS_PUBLISHED:
            if not self.request.user.is_authenticated:
                raise Http404("Новость не найдена")
            if not (self.request.user == obj.author or self.request.user.is_staff):
                raise Http404("Новость не найдена")
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['comments'] = self.object.comments.filter(
            parent=None,
            is_deleted=False,
            status=Comment.STATUS_APPROVED
        ).select_related('user')

        if self.request.user.is_authenticated:
            context['user_reaction'] = self.object.get_user_reaction(self.request.user)
        else:
            context['user_reaction'] = None

        context['likes_count'] = self.object.get_likes_count()
        context['dislikes_count'] = self.object.get_dislikes_count()
        context['is_pending'] = (self.object.status == News.STATUS_PENDING)
        return context


class EditNewsView(LoginRequiredMixin, UpdateView):
    model = News
    fields = ['title', 'content', 'image', 'category']
    template_name = 'news/edit_news.html'

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_staff:
            return queryset.filter(author=self.request.user, status=News.STATUS_PENDING)
        return queryset

    def form_valid(self, form):
        messages.success(self.request, 'Новость успешно обновлена!')
        return super().form_valid(form)

    def get_success_url(self):
        return f'/news/{self.object.slug}/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


class WithdrawNewsView(LoginRequiredMixin, View):
    def post(self, request, news_id):
        news = get_object_or_404(News, id=news_id)

        if request.user != news.author:
            messages.error(request, 'У вас нет прав на отзыв этой новости.')
            return redirect(f'/news/{news.slug}/')

        if news.status != News.STATUS_PENDING:
            messages.error(request, 'Можно отозвать только новость на модерации.')
            return redirect(f'/news/{news.slug}/')

        news.delete()
        messages.success(request, 'Новость успешно отозвана с модерации.')
        return redirect('/profile/')


class DeleteCommentView(LoginRequiredMixin, View):
    def post(self, request, comment_id):
        comment = get_object_or_404(Comment, id=comment_id)

        if request.user == comment.user or request.user.is_staff:
            comment.soft_delete()

            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Комментарий удален!'})

            messages.success(request, 'Комментарий удален!')
            return redirect(f'/news/{comment.news.slug}/')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': 'Нет прав'}, status=403)

            messages.error(request, 'У вас нет прав на удаление этого комментария.')
            return redirect(f'/news/{comment.news.slug}/')


class ModerationQueueView(UserPassesTestMixin, ListView):
    model = News
    template_name = 'news/moderation_queue.html'
    context_object_name = 'news_list'
    paginate_by = 20

    def test_func(self):
        user = self.request.user
        return user.groups.filter(name='Модератор').exists() or user.is_staff

    def get_queryset(self):
        return News.objects.filter(status=News.STATUS_PENDING).select_related('category', 'author')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


class ModerateNewsView(UserPassesTestMixin, UpdateView):
    model = News
    fields = ['status', 'category']
    template_name = 'news/moderate_news.html'
    success_url = '/moderation/queue/'

    def test_func(self):
        user = self.request.user
        return user.groups.filter(name='Модератор').exists() or user.is_staff

    def form_valid(self, form):
        news = form.save(commit=False)
        old_news = News.objects.get(pk=news.pk)
        category_changed = old_news.category != news.category
        old_category = old_news.category.name if category_changed else None

        if old_news.status == News.STATUS_PENDING:
            ModerationLog.objects.create(
                moderator=self.request.user,
                news=news,
                action=news.status,
                reason=self.request.POST.get('reason', '')
            )

            if category_changed and news.status == News.STATUS_PUBLISHED:
                messages.success(
                    self.request,
                    f'Новость "{news.title}" опубликована! Категория изменена с "{old_category}" на "{news.category.name}".'
                )
            elif news.status == News.STATUS_PUBLISHED:
                messages.success(self.request, f'Новость "{news.title}" опубликована!')
            elif news.status == News.STATUS_REJECTED:
                messages.warning(self.request, f'Новость "{news.title}" отклонена.')

            if category_changed and news.status == News.STATUS_PUBLISHED:
                messages.info(
                    self.request,
                    f'Категория изменена с "{old_category}" на "{news.category.name}"'
                )
        news.save()
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context