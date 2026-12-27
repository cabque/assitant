from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework import routers

from . import views
from .views import (
    ScoreItemViewSet,
    StudentProfileViewSet,
    SubmissionViewSet,
    custom_login,
    custom_logout,
    register,
    submission_approve,
    submission_proof,
    submission_reject,
    submission_revoke,
    upload_proof,
)

app_name = 'students'

router = routers.DefaultRouter()
router.register(r'students', StudentProfileViewSet, basename='studentprofile')
router.register(r'score-items', ScoreItemViewSet, basename='scoreitem')
router.register(r'submissions', SubmissionViewSet, basename='submission')

urlpatterns = [
    # API 路由
    path('', include(router.urls)),

    # 首页与认证
    path('', views.home, name='home'),
    path('home/', views.home, name='home'),
    path('login/', custom_login, name='login'),
    path('logout/', custom_logout, name='logout'),
    path('register/', register, name='register'),

    # 密码重置
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),

    # 学生页面
    path('personal-info/', views.personal_info, name='personal-info'),
    path('upload-proof/', upload_proof, name='upload-proof'),
    path('submission-history/', views.submission_history, name='submission-history'),

    # 提交操作
    path('submission-revoke/<int:pk>/', submission_revoke, name='submission-revoke'),
    path('submission-approve/<int:pk>/', submission_approve, name='submission-approve'),
    path('submission-reject/<int:pk>/', submission_reject, name='submission-reject'),
    path('submission-proof/<int:pk>/', submission_proof, name='submission-proof'),

    # 学生详情与编辑
    path('student-detail/<int:pk>/', views.student_detail, name='student-detail'),
    path('edit-student-info/<int:student_id>/', views.edit_student_info, name='edit-student-info'),

    # 兼容旧路径
    path('students/logout/', custom_logout, name='students-logout'),
]
