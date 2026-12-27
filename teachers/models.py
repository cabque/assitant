from django.contrib.auth.models import Group, User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class TeacherProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher_profile"
    )
    full_name = models.CharField("真实姓名", max_length=100)
    teacher_id = models.CharField("工号", max_length=20, unique=True, default="000000")
    department = models.CharField("部门", max_length=50, default="未填写")
    email = models.EmailField("邮箱", max_length=100, blank=True)
    phone = models.CharField("联系电话", max_length=20, blank=True)
    last_updated = models.DateTimeField("最后更新时间", auto_now=True)

    def __str__(self):
        return f"{self.full_name}（{self.teacher_id} - {self.department}）"


@receiver(post_save, sender=TeacherProfile)
def grant_teacher_permissions(sender, instance, created, **kwargs):
    """老师档案创建后，自动加入 teachers 组并赋予 staff 权限。"""
    user = instance.user
    group, _ = Group.objects.get_or_create(name='teachers')
    user.groups.add(group)
    if not user.is_staff:
        user.is_staff = True
        user.save(update_fields=['is_staff'])
