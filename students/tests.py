import os
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from teachers.models import TeacherProfile

from .models import ScoreItem, StudentProfile, Submission


TEST_MEDIA_ROOT = os.environ.get('DJANGO_TEST_MEDIA_ROOT')


class MediaRootMixin:
    @classmethod
    def setUpClass(cls):
        if TEST_MEDIA_ROOT:
            cls._media_root = os.path.join(TEST_MEDIA_ROOT, cls.__name__)
            os.makedirs(cls._media_root, exist_ok=True)
        else:
            cls._media_root = tempfile.mkdtemp(prefix='assitant-test-media-')
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        if not TEST_MEDIA_ROOT:
            shutil.rmtree(cls._media_root, ignore_errors=True)


class StudentModelTest(MediaRootMixin, TestCase):
    def test_student_str_contains_number_and_major(self):
        user = User.objects.create_user(username='testuser')
        student = StudentProfile.objects.create(
            user=user,
            full_name='Test Student',
            student_id='123456',
            major='计算机科学与技术',
        )
        self.assertEqual(student.full_name, 'Test Student')
        self.assertIn('123456', str(student))
        self.assertIn('计算机科学与技术', str(student))


class ScoreWorkflowTests(MediaRootMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(
            'teacher', password='pass12345', is_staff=True
        )
        cls.student_user = User.objects.create_user('student', password='pass12345')
        cls.student = StudentProfile.objects.create(
            user=cls.student_user,
            full_name='张三',
            student_id='2024001',
            major='计算机科学与技术',
        )
        cls.other_user = User.objects.create_user('other', password='pass12345')
        cls.other = StudentProfile.objects.create(
            user=cls.other_user,
            full_name='李四',
            student_id='2024002',
            major='软件工程',
        )
        cls.item = ScoreItem.objects.create(
            name='国家级竞赛一等奖',
            category='competition',
            level='国家级',
            score=3.0,
        )
        cls.pending = Submission.objects.create(
            student=cls.student,
            score_item=cls.item,
            status='pending',
        )
        cls.pending.proof_file.save('proof.pdf', ContentFile(b'%PDF-1.4 test'), save=True)

    def test_approve_updates_total_score(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse('students:submission-approve', args=[self.pending.pk])
        )
        self.assertIn(response.status_code, (200, 302))
        self.pending.refresh_from_db()
        self.student.refresh_from_db()
        self.assertEqual(self.pending.status, 'approved')
        self.assertEqual(self.pending.reviewer, self.staff)
        self.assertEqual(self.student.total_score, 3.0)

    def test_reject_does_not_add_score(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse('students:submission-reject', args=[self.pending.pk])
        )
        self.assertIn(response.status_code, (200, 302))
        self.pending.refresh_from_db()
        self.student.refresh_from_db()
        self.assertEqual(self.pending.status, 'rejected')
        self.assertEqual(self.student.total_score, 0)

    def test_deleting_approved_submission_recalculates_total(self):
        self.pending.status = 'approved'
        self.pending.save()
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_score, 3.0)
        self.pending.delete()
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_score, 0)

    def test_changing_score_item_recalculates_approved_students(self):
        self.pending.status = 'approved'
        self.pending.save()
        self.item.score = 5.0
        self.item.save()
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_score, 5.0)

    def test_student_can_only_view_own_submission_detail(self):
        url = reverse('submission-detail', args=[self.pending.pk])

        anonymous = self.client_class()
        response = anonymous.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

        other_client = self.client_class()
        other_client.force_login(self.other_user)
        self.assertEqual(other_client.get(url).status_code, 403)

        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(url).status_code, 200)

        staff_client = self.client_class()
        staff_client.force_login(self.staff)
        self.assertEqual(staff_client.get(url).status_code, 200)

    def test_proof_file_access_is_restricted(self):
        url = reverse('students:submission-proof', args=[self.pending.pk])

        anonymous = self.client_class()
        self.assertEqual(anonymous.get(url).status_code, 302)

        other_client = self.client_class()
        other_client.force_login(self.other_user)
        self.assertEqual(other_client.get(url).status_code, 403)

        self.client.force_login(self.student_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        b''.join(response.streaming_content)
        response.close()

        staff_client = self.client_class()
        staff_client.force_login(self.staff)
        self.assertEqual(staff_client.get(url).status_code, 200)

    def test_upload_rejects_unsupported_file_extension(self):
        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('students:upload-proof'),
            {
                'score_item': str(self.item.pk),
                'proof_file': SimpleUploadedFile(
                    'malware.exe', b'not a proof', content_type='application/octet-stream'
                ),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '仅支持 PDF、Word、JPG、PNG')
        self.assertEqual(Submission.objects.count(), 1)

    def test_upload_creates_pending_submission(self):
        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('students:upload-proof'),
            {
                'score_item': str(self.item.pk),
                'proof_file': SimpleUploadedFile(
                    'award.pdf', b'%PDF-1.4 award', content_type='application/pdf'
                ),
                'additional_info': '测试材料',
            },
        )
        self.assertEqual(response.status_code, 302)
        created = Submission.objects.exclude(pk=self.pending.pk).get()
        self.assertEqual(created.student, self.student)
        self.assertEqual(created.status, 'pending')

    def test_updating_personal_info_does_not_reset_total_score(self):
        self.pending.status = 'approved'
        self.pending.save()
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_score, 3.0)

        self.client.force_login(self.student_user)
        response = self.client.post(
            reverse('students:personal-info'),
            {
                'username': 'student',
                'student_id': '2024001',
                'full_name': '张三',
                'major': '计算机科学与技术',
                'grade': '2024级',
                'class_name': '计科1班',
                'email': 'student@example.com',
                'phone': '13800000000',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_score, 3.0)
        self.assertEqual(self.student.grade, '2024级')


    def test_key_pages_render(self):
        anonymous = self.client_class()
        for name in ['login', 'students:register']:
            response = anonymous.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

        self.client.force_login(self.student_user)
        for name, args in [
            ('home', None),
            ('students:home', None),
            ('students:upload-proof', None),
            ('students:submission-history', None),
            ('students:personal-info', None),
            ('students:student-detail', [self.student.pk]),
        ]:
            url = reverse(name, args=args) if args else reverse(name)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, name)

        staff_client = self.client_class()
        staff_client.force_login(self.staff)
        for name, args in [
            ('submission-list', None),
            ('students:scoreitem-list', None),
            ('students:studentprofile-list', None),
            ('students:student-detail', [self.student.pk]),
        ]:
            url = reverse(name, args=args) if args else reverse(name)
            response = staff_client.get(url)
            self.assertEqual(response.status_code, 200, name)

    def test_home_shows_real_student_count(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_students'], 2)


class TeacherAccessTests(MediaRootMixin, TestCase):
    def test_teacher_profile_grants_staff_and_dashboard_access(self):
        user = User.objects.create_user('teacher1', password='pass12345')
        TeacherProfile.objects.create(
            user=user,
            full_name='王老师',
            teacher_id='T001',
            department='计算机学院',
        )
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.groups.filter(name='teachers').exists())

        client = Client()
        client.force_login(user)
        response = client.get(reverse('teachers:teacher_dashboard'))
        self.assertEqual(response.status_code, 200)

        student_user = User.objects.create_user('student1', password='pass12345')
        StudentProfile.objects.create(
            user=student_user,
            full_name='学生甲',
            student_id='2024101',
            major='计算机科学与技术',
        )
        client.force_login(student_user)
        response = client.get(reverse('teachers:teacher_dashboard'))
        self.assertEqual(response.status_code, 302)
