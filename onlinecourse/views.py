"""Catalog, enrollment, and assessment views."""

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views import generic
from django.views.decorators.http import require_POST, require_safe

from .forms import RegistrationForm
from .models import Course, Enrollment, Question, Submission

PASS_PERCENT = 80


def registration_request(request):
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("onlinecourse:index")
    return render(request, "onlinecourse/user_registration_bootstrap.html", {"form": form})


class CourseListView(generic.ListView):
    template_name = "onlinecourse/course_list_bootstrap.html"
    context_object_name = "course_list"

    def get_queryset(self):
        return Course.objects.order_by("-total_enrollment", "pk")[:10]


class CourseDetailView(generic.DetailView):
    model = Course
    template_name = "onlinecourse/course_details_bootstrap.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        is_enrolled = user.is_authenticated and Enrollment.objects.filter(
            user=user, course=self.object,
        ).exists()
        context["is_enrolled"] = is_enrolled
        if is_enrolled:
            context["questions"] = course_questions(self.object.pk)
        return context


def course_questions(course_id):
    return (
        Question.objects.filter(lesson__course_id=course_id)
        .order_by("lesson__order", "lesson_id", "pk")
        .prefetch_related("choices")
    )


@login_required
@require_POST
def enroll(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    with transaction.atomic():
        _, created = Enrollment.objects.get_or_create(
            user=request.user, course=course, defaults={"mode": Enrollment.HONOR},
        )
        if created:
            Course.objects.filter(pk=course.pk).update(total_enrollment=F("total_enrollment") + 1)
    return redirect("onlinecourse:course_details", pk=course.pk)


@login_required
@require_POST
@transaction.atomic
def submit(request, course_id):
    enrollment = get_object_or_404(Enrollment, user=request.user, course_id=course_id)
    questions = list(course_questions(course_id))
    if not questions:
        return HttpResponseBadRequest("No assessment is available for this course.")

    allowed_choices = {
        str(choice.pk): choice.pk for question in questions for choice in question.choices.all()
    }
    selected_values = set(request.POST.getlist("choices"))
    if not selected_values <= allowed_choices.keys():
        return HttpResponseBadRequest("Select only answers from this course's assessment.")
    selected_ids = {allowed_choices[value] for value in selected_values}

    results = []
    for question in questions:
        choices = list(question.choices.all())
        correct_ids = {choice.pk for choice in choices if choice.is_correct}
        chosen_ids = {choice.pk for choice in choices if choice.pk in selected_ids}
        is_correct = bool(correct_ids) and chosen_ids == correct_ids
        results.append({
            "question_text": question.question_text,
            "possible": question.grade,
            "earned": question.grade if is_correct else 0,
            "is_correct": is_correct,
            "choices": [
                {
                    "text": choice.choice_text,
                    "is_selected": choice.pk in chosen_ids,
                    "is_correct": choice.is_correct,
                }
                for choice in choices
            ],
        })

    submission = Submission.objects.create(enrollment=enrollment, question_results=results)
    submission.choices.set(selected_ids)
    return redirect("onlinecourse:show_exam_result", course_id=course_id, submission_id=submission.pk)


@login_required
@require_safe
def show_exam_result(request, course_id, submission_id):
    submission = get_object_or_404(
        Submission.objects.select_related("enrollment__course"),
        pk=submission_id,
        enrollment__course_id=course_id,
        enrollment__user=request.user,
    )
    results = submission.question_results
    earned = sum(result["earned"] for result in results)
    possible = sum(result["possible"] for result in results)
    passed = possible > 0 and earned * 100 >= possible * PASS_PERCENT
    return render(request, "onlinecourse/exam_result_bootstrap.html", {
        "course": submission.enrollment.course,
        "results": results,
        "earned": earned,
        "possible": possible,
        "percentage": round(earned * 100 / possible, 1) if possible else 0,
        "passed": passed,
    })
