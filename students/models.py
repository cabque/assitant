from django.contrib.auth.models import Group, User
from django.db import models
from django.db.models import Sum
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


class StudentProfile(models.Model):
    user = models.OneToOneField(
        User, verbose_name="用户", on_delete=models.CASCADE, related_name="profile"
    )
    full_name = models.CharField("真实姓名", max_length=100)
    student_id = models.CharField("学号", max_length=20, unique=True, default="000000")
    major = models.CharField("专业", max_length=50, default="未填写")
    grade = models.CharField("年级", max_length=20, default="2023级")
    class_name = models.CharField("班级", max_length=20, default="未填写")
    email = models.EmailField("邮箱", max_length=100, blank=True)
    phone = models.CharField("联系电话", max_length=20, blank=True)
    total_score = models.FloatField("总加分", default=0)
    last_updated = models.DateTimeField("最后更新时间", auto_now=True)

    def __str__(self):
        return f"{self.full_name}（{self.student_id} - {self.major}）"

    class Meta:
        verbose_name = '学生档案'
        verbose_name_plural = '学生档案'


class ScoreItem(models.Model):
    CATEGORY_CHOICES = [
        ('competition', '竞赛'),
        ('thesis', '论文'),
        ('patent', '专利'),
        ('scholarship', '奖学金'),
        ('other', '其他'),
    ]
    name = models.CharField("项目名称", max_length=100)
    category = models.CharField("类别", max_length=20, choices=CATEGORY_CHOICES)
    level = models.CharField("级别", max_length=50)
    score = models.FloatField("对应分值")
    description = models.TextField("项目说明", blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.category} - {self.level}（{self.score}分）"

    class Meta:
        verbose_name = '加分项目'
        verbose_name_plural = '加分项目'


class Submission(models.Model):
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '审核通过'),
        ('rejected', '审核拒绝'),
        ('revoked', '已撤回'),
    ]
    student = models.ForeignKey(
        StudentProfile,
        verbose_name="学生",
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    score_item = models.ForeignKey(
        ScoreItem, verbose_name="加分项目", on_delete=models.CASCADE
    )
    proof_file = models.FileField("证明文件", upload_to='proofs/')
    additional_info = models.TextField("补充说明", blank=True)
    status = models.CharField(
        "状态", max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    submitted_at = models.DateTimeField("提交时间", auto_now_add=True)
    reviewed_at = models.DateTimeField("审核时间", null=True, blank=True)
    reviewer = models.ForeignKey(
        User,
        verbose_name="审核人",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    reviewer_comment = models.TextField("审核意见", blank=True, null=True)

    def __str__(self):
        return f"{self.student.full_name} - {self.score_item.name}（{self.get_status_display()}）"

    class Meta:
        verbose_name = '提交记录'
        verbose_name_plural = '提交记录'
        ordering = ['-submitted_at']


class StudentInfoChangeLog(models.Model):
    """学生信息变更日志，记录教师编辑学生档案的历史。"""
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='info_change_logs'
    )
    editor = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='student_info_edits'
    )
    field_name = models.CharField(max_length=50, verbose_name='修改字段')
    old_value = models.TextField(blank=True, null=True, verbose_name='修改前值')
    new_value = models.TextField(blank=True, null=True, verbose_name='修改后值')
    change_time = models.DateTimeField(auto_now_add=True, verbose_name='修改时间')

    def __str__(self):
        return (
            f'{self.editor.username} 修改 {self.student.user.username} '
            f'的 {self.field_name} 字段'
        )

    class Meta:
        verbose_name = '学生信息变更日志'
        verbose_name_plural = '学生信息变更日志'
        ordering = ['-change_time']


def recalculate_student_total(student_id):
    """按已通过的提交记录重算学生总加分。"""
    total = (
        Submission.objects.filter(student_id=student_id, status='approved')
        .aggregate(total=Sum('score_item__score'))['total']
        or 0
    )
    StudentProfile.objects.filter(pk=student_id).update(total_score=round(total, 2))


@receiver(post_save, sender=StudentProfile)
def add_student_to_group(sender, instance, created, **kwargs):
    if created and not instance.user.is_superuser:
        group, _ = Group.objects.get_or_create(name='students')
        instance.user.groups.add(group)


@receiver(post_save, sender=Submission)
def recalculate_total_on_submission_save(sender, instance, **kwargs):
    recalculate_student_total(instance.student_id)


@receiver(post_delete, sender=Submission)
def recalculate_total_on_submission_delete(sender, instance, **kwargs):
    recalculate_student_total(instance.student_id)


@receiver(post_save, sender=ScoreItem)
def recalculate_total_on_score_item_save(sender, instance, **kwargs):
    student_ids = (
        Submission.objects.filter(score_item=instance, status='approved')
        .values_list('student_id', flat=True)
        .distinct()
    )
    for student_id in student_ids:
        recalculate_student_total(student_id)
