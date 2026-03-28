from django.views.generic import TemplateView


class AboutView(TemplateView):
    template_name = 'pages/about.html'


class ContactsView(TemplateView):
    template_name = 'pages/contacts.html'


class TermsView(TemplateView):
    template_name = 'pages/terms.html'