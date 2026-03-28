from apps.news.models import News
from django.utils.text import slugify

print("Проверка новостей без slug:")
empty_slug = News.objects.filter(slug='')
print(f"Найдено новостей без slug: {empty_slug.count()}")

for news in News.objects.filter(slug=''):
    print(f"\nОбработка: {news.title}")
    base_slug = slugify(news.title)[:250]
    news.slug = base_slug
    counter = 1

    while News.objects.filter(slug=news.slug).exclude(id=news.id).exists():
        if len(base_slug) + len(str(counter)) + 1 > 255:
            base_slug = base_slug[:255 - len(str(counter)) - 1]
        news.slug = f"{base_slug}-{counter}"
        counter += 1

    news.save()
    print(f"Исправлен: {news.title} -> {news.slug}")

print("\nВсе новости после исправления:")
for news in News.objects.all():
    print(f"ID: {news.id}, Title: {news.title[:50]}, Slug: '{news.slug}'")

print("\nГотово!")