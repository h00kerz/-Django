from django.urls import path
from . import views

app_name = 'news'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('news/propose/', views.ProposeNewsView.as_view(), name='propose_news'),
    path('search/', views.SearchView.as_view(), name='search'),
    path('news/<slug:slug>/comment/', views.AddCommentView.as_view(), name='add_comment'),
    path('reaction/', views.AddReactionView.as_view(), name='add_reaction'),
    path('comment/<int:comment_id>/delete/', views.DeleteCommentView.as_view(), name='delete_comment'),
    path('category/<slug:slug>/', views.CategoryNewsView.as_view(), name='category'),
    path('news/<slug:slug>/', views.NewsDetailView.as_view(), name='news_detail'),
    path('news/<slug:slug>/edit/', views.EditNewsView.as_view(), name='edit_news'),
    path('news/<int:news_id>/withdraw/', views.WithdrawNewsView.as_view(), name='withdraw_news'),
    path('moderation/queue/', views.ModerationQueueView.as_view(), name='moderation_queue'),
    path('moderation/comments/', views.CommentModerationQueueView.as_view(), name='comment_moderation_queue'),
    path('moderation/comments/<int:pk>/', views.ModerateCommentView.as_view(), name='moderate_comment'),
    path('moderation/categories/', views.CategoryListView.as_view(), name='category_list'),
    path('moderation/categories/create/', views.CategoryCreateView.as_view(), name='category_create'),
    path('moderation/categories/<int:pk>/delete/', views.CategoryDeleteView.as_view(), name='category_delete'),
    path('moderation/news/<int:pk>/', views.ModerateNewsView.as_view(), name='moderate_news'),
]