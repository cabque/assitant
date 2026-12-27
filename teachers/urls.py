from django.urls import path

from . import views

app_name = 'teachers'

urlpatterns = [
    path('dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('profile/', views.teacher_profile, name='teacher_profile'),
    path('review/<int:submission_id>/', views.review_submission, name='review_submission'),
]
