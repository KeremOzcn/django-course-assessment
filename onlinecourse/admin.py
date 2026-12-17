from django.contrib import admin

from .models import Choice, Course, Instructor, Learner, Lesson, Question, Submission


class LessonInline(admin.StackedInline):
    model = Lesson
    extra = 0
    show_change_link = True


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0
    show_change_link = True


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    inlines = [LessonInline]
    list_display = ["name", "pub_date"]
    list_filter = ["pub_date"]
    search_fields = ["name", "description"]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    inlines = [QuestionInline]
    list_display = ["title", "course", "order"]
    list_filter = ["course"]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [ChoiceInline]
    list_display = ["question_text", "lesson", "grade"]
    list_filter = ["lesson__course"]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ["id", "enrollment", "submitted_at"]
    readonly_fields = ["enrollment", "choices", "submitted_at", "question_results"]

    def has_add_permission(self, request):
        return False


admin.site.register(Choice)
admin.site.register(Instructor)
admin.site.register(Learner)
