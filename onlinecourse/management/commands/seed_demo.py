from django.core.management.base import BaseCommand
from django.db import transaction

from onlinecourse.models import Choice, Course, Lesson, Question


LESSONS = [
    (
        "Models and migrations",
        "A Django model describes data and its relationships. Generate migrations from model changes, then apply them to update the database.",
        "Which command applies pending migrations?",
        4,
        [("python manage.py makemigrations", False), ("python manage.py migrate", True), ("python manage.py runserver", False)],
    ),
    (
        "Views and URL patterns",
        "URL patterns map request paths to views. A view handles a request and returns a response.",
        "What is a URL pattern used to select?",
        3,
        [("The database engine", False), ("An installed Django app", False), ("The view that handles the request", True)],
    ),
    (
        "Templates and form safety",
        "Templates render HTML from context. Use POST for actions that change data and include Django’s CSRF token in same-site forms.",
        "What should a Django form use when it changes data?",
        3,
        [("A POST request", True), ("Django’s CSRF token", True), ("A GET request with answers in the URL", False)],
    ),
]


class Command(BaseCommand):
    help = "Create a sample Django course with three assessment questions."

    @transaction.atomic
    def handle(self, *args, **options):
        course, _ = Course.objects.get_or_create(
            name="Django Foundations",
            defaults={"description": "Learn how Django connects models, views, URLs, and templates."},
        )
        for order, (title, content, question_text, grade, choices) in enumerate(LESSONS):
            lesson, _ = Lesson.objects.get_or_create(
                course=course, title=title, defaults={"order": order, "content": content},
            )
            question, _ = Question.objects.get_or_create(
                lesson=lesson, question_text=question_text, defaults={"grade": grade},
            )
            for text, is_correct in choices:
                Choice.objects.get_or_create(
                    question=question, choice_text=text, defaults={"is_correct": is_correct},
                )
        self.stdout.write(self.style.SUCCESS(f"Demo course ready at /onlinecourse/{course.pk}/"))
