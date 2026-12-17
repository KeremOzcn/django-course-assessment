from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "onlinecourse"
urlpatterns = [
    path("", views.CourseListView.as_view(), name="index"),
    path("registration/", views.registration_request, name="registration"),
    path("login/", auth_views.LoginView.as_view(
        template_name="onlinecourse/user_login_bootstrap.html",
    ), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("<int:pk>/", views.CourseDetailView.as_view(), name="course_details"),
    path("<int:course_id>/enroll/", views.enroll, name="enroll"),
    path("<int:course_id>/submit/", views.submit, name="submit"),
    path("<int:course_id>/exam_result/<int:submission_id>/", views.show_exam_result, name="show_exam_result"),
]
