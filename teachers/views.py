from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from students.models import Submission


@login_required
def teacher_dashboard(request):
    if not request.user.is_staff:
        return redirect('home')

    pending_submissions = Submission.objects.filter(status='pending')
    recent_reviews = Submission.objects.filter(
        status__in=['approved', 'rejected']
    ).order_by('-reviewed_at')[:10]
    stats = {
        'pending_count': pending_submissions.count(),
        'total_submissions': Submission.objects.count(),
        'approved_count': Submission.objects.filter(status='approved').count(),
        'rejected_count': Submission.objects.filter(status='rejected').count(),
    }
    teacher = getattr(request.user, 'teacher_profile', None)
    return render(request, 'teachers/dashboard.html', {
        'teacher': teacher,
        'pending_submissions': pending_submissions,
        'recent_reviews': recent_reviews,
        'stats': stats,
        'is_teacher': True,
        'user': request.user,
    })


@login_required
def review_submission(request, submission_id):
    if not request.user.is_staff:
        return redirect('home')
    return redirect('submission-detail', pk=submission_id)


@login_required
def teacher_profile(request):
    if not request.user.is_staff:
        return redirect('home')
    return render(request, 'teachers/profile.html', {
        'teacher': getattr(request.user, 'teacher_profile', None),
        'is_teacher': True,
        'user': request.user,
    })
