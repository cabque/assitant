from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from students.views import (
    StudentProfileViewSet,
    SubmissionViewSet,
    custom_login,
    custom_logout,
    home,
    personal_info,
    student_detail,
    submission_approve,
    submission_detail,
    submission_history,
    submission_proof,
    submission_reject,
    submission_revoke,
    upload_proof,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # API 路由（含 students 命名空间）
    path('api/', include('students.urls')),
    path(
        'api/studentprofile-list/',
        StudentProfileViewSet.as_view({'get': 'list'}),
        name='api-studentprofile-list',
    ),

    # 页面路由
    path('', home, name='home'),
    path('home/', home, name='home'),
    path('login/', custom_login, name='login'),
    path('logout/', custom_logout, name='logout'),
    path('personal-info/', personal_info, name='personal-info'),
    path('submission-history/', submission_history, name='submission-history'),
    path(
        'submission-list/',
        SubmissionViewSet.as_view({'get': 'list'}),
        name='submission-list',
    ),
    path('upload-proof/', upload_proof, name='upload-proof'),
    path('submission-revoke/<int:pk>/', submission_revoke, name='submission-revoke'),
    path('submission-approve/<int:pk>/', submission_approve, name='submission-approve'),
    path('submission-reject/<int:pk>/', submission_reject, name='submission-reject'),
    path('submission-detail/<int:pk>/', submission_detail, name='submission-detail'),
    path('submission-proof/<int:pk>/', submission_proof, name='submission-proof'),
    path('students/student-detail/<int:pk>/', student_detail, name='student-detail'),

    # 教师端
    path('teachers/', include('teachers.urls')),
]

if settings.DEBUG:
    # 证明材料由 submission_proof 视图按权限返回，不再直接暴露 /media/。
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
