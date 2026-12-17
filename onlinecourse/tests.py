from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .models import Choice, Course, Enrollment, Submission


class AssessmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.course = Course.objects.get(name="Django Foundations")
        cls.reader = get_user_model().objects.create_user("learner")
        cls.other_reader = get_user_model().objects.create_user("other-learner")
        Enrollment.objects.create(course=cls.course, user=cls.reader)
        Enrollment.objects.create(course=cls.course, user=cls.other_reader)
        cls.detail_url = reverse("onlinecourse:course_details", args=[cls.course.pk])
        cls.submit_url = reverse("onlinecourse:submit", args=[cls.course.pk])
        cls.correct_choices = list(Choice.objects.filter(
            is_correct=True, question__lesson__course=cls.course,
        ).values_list("pk", flat=True))

    def setUp(self):
        self.client.force_login(self.reader)

    def submit_answers(self, choices):
        return self.client.post(self.submit_url, {"choices": choices}, follow=True)

    def test_course_detail_lists_lessons_in_order_and_renders_exam_form(self):
        response = self.client.get(self.detail_url)
        self.assertTemplateUsed(response, "onlinecourse/course_details_bootstrap.html")
        self.assertContains(response, "Django Foundations")
        lesson_titles = [lesson.title for lesson in response.context["course"].lesson_set.all()]
        self.assertEqual(lesson_titles, [
            "Models and migrations", "Views and URL patterns", "Templates and form safety",
        ])
        for title in lesson_titles:
            self.assertContains(response, title)
        self.assertContains(response, "Submit exam")

    def test_perfect_attempt_persists_selected_choices_and_shows_results(self):
        response = self.submit_answers(self.correct_choices)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Congratulations!")
        self.assertContains(response, "10/10")
        self.assertContains(response, "100%")
        self.assertContains(response, "Answer review")
        self.assertSetEqual(
            set(Submission.objects.get().choices.values_list("id", flat=True)),
            set(self.correct_choices),
        )

    def test_multi_select_requires_every_correct_option_and_no_wrong_options(self):
        correct = Choice.objects.get(choice_text="A POST request")
        wrong = correct.question.choices.get(is_correct=False)
        partial = self.submit_answers([pk for pk in self.correct_choices if pk != correct.pk])
        overselected = self.submit_answers(self.correct_choices + [wrong.pk])
        for response in (partial, overselected):
            self.assertContains(response, "Assessment not passed")
            self.assertEqual(response.context["earned"], 7)
            self.assertEqual(response.context["possible"], 10)

    def test_result_stays_the_same_when_the_course_changes(self):
        first_response = self.submit_answers(self.correct_choices)
        result_url = first_response.redirect_chain[-1][0]
        choice = Choice.objects.get(pk=self.correct_choices[0])
        choice.choice_text = "Replacement answer after the exam"
        choice.is_correct = False
        choice.save()
        self.assertContains(self.client.get(result_url), "10/10")
        self.assertNotContains(self.client.get(result_url), choice.choice_text)

    def test_submission_requires_enrollment_and_uses_only_allowed_choice_ids(self):
        self.assertEqual(self.client.get(self.submit_url).status_code, 405)
        self.assertEqual(self.client.post(self.submit_url, {"choices": ["invalid"]}).status_code, 400)
        self.assertEqual(Submission.objects.count(), 0)

        unenrolled = get_user_model().objects.create_user("visitor")
        self.client.force_login(unenrolled)
        self.assertNotContains(self.client.get(self.detail_url), "Submit exam")
        self.assertEqual(self.client.post(self.submit_url).status_code, 404)
        self.client.logout()
        self.assertRedirects(
            self.client.post(self.submit_url),
            f"{reverse('onlinecourse:login')}?next={self.submit_url}",
        )

    def test_enrollment_is_idempotent_and_result_belongs_to_its_learner(self):
        visitor = get_user_model().objects.create_user("third-learner")
        self.client.force_login(visitor)
        enroll_url = reverse("onlinecourse:enroll", args=[self.course.pk])
        for _ in range(2):
            self.assertRedirects(self.client.post(enroll_url), self.detail_url)
        self.course.refresh_from_db()
        self.assertEqual(self.course.total_enrollment, 1)
        self.assertEqual(Enrollment.objects.filter(course=self.course, user=visitor).count(), 1)

        result_url = self.submit_answers(self.correct_choices).redirect_chain[-1][0]
        self.client.force_login(self.other_reader)
        self.assertEqual(self.client.get(result_url).status_code, 404)

    def test_exam_post_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.reader)
        self.assertEqual(csrf_client.post(self.submit_url).status_code, 403)
        self.assertEqual(Submission.objects.count(), 0)
