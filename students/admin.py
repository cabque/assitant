from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import ScoreItem, StudentProfile, Submission


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'full_name', 'student_id', 'major', 'grade',
        'class_name', 'email', 'phone', 'total_score', 'last_updated',
    )
    search_fields = ('full_name', 'student_id', 'major', 'class_name', 'email')
    list_filter = ('major', 'grade', 'class_name')
    ordering = ('-total_score',)
    readonly_fields = ('total_score', 'last_updated')
    fieldsets = (
        ('基本信息', {
            'fields': ('user', 'full_name', 'student_id', 'email', 'phone')
        }),
        ('学业信息', {
            'fields': ('major', 'grade', 'class_name')
        }),
        ('加分信息', {
            'fields': ('total_score', 'last_updated')
        }),
    )
    verbose_name = '学生档案'
    verbose_name_plural = '学生档案'


@admin.register(ScoreItem)
class ScoreItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'level', 'score', 'created_at')
    list_filter = ('category', 'level')
    search_fields = ('name', 'description')
    verbose_name = '加分项目'
    verbose_name_plural = '加分项目'


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser or request.user.is_staff:
            return qs
        return qs.none()

    list_display = (
        'id', 'student', 'score_item', 'status', 'submitted_at',
        'reviewed_at', 'reviewer',
    )
    list_filter = (
        'status', 'submitted_at', 'reviewed_at',
        'score_item__category', 'reviewer',
    )
    search_fields = (
        'student__full_name', 'student__student_id', 'score_item__name',
        'reviewer_comment', 'additional_info',
    )
    readonly_fields = ('submitted_at', 'reviewed_at', 'proof_link')
    ordering = ('-submitted_at',)
    actions = ['approve_submissions', 'reject_submissions']
    verbose_name = '提交记录'
    verbose_name_plural = '提交记录'

    @admin.display(description='证明材料')
    def proof_link(self, obj):
        if not obj or not obj.pk or not obj.proof_file:
            return '未上传'
        url = reverse('students:submission-proof', args=[obj.pk])
        return format_html(
            '<a href="{}" target="_blank" rel="noopener">查看证明材料</a>', url
        )

    def approve_submissions(self, request, queryset):
        pending = list(queryset.filter(status='pending'))
        for submission in pending:
            submission.status = 'approved'
            submission.reviewer = request.user
            submission.reviewed_at = timezone.now()
            submission.save()
        self.message_user(request, f"已成功批准 {len(pending)} 条申请")

    approve_submissions.short_description = "批量批准所选申请"

    def reject_submissions(self, request, queryset):
        pending = list(queryset.filter(status='pending'))
        for submission in pending:
            submission.status = 'rejected'
            submission.reviewer = request.user
            submission.reviewed_at = timezone.now()
            submission.save()
        self.message_user(request, f"已成功驳回 {len(pending)} 条申请")

    reject_submissions.short_description = "批量驳回所选申请"

    fieldsets = (
        ('申请信息', {
            'fields': ('student', 'score_item', 'additional_info', 'proof_link')
        }),
        ('审核信息', {
            'fields': ('status', 'reviewer_comment', 'reviewer')
        }),
        ('时间信息', {
            'fields': ('submitted_at', 'reviewed_at')
        }),
    )
