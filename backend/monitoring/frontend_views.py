import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.db.models import Q
from datetime import date
from django.utils import timezone

from accounts.models import User
from projects.models import Project, ProjectTeam
from schedules.models import Activity, ActivityDependency, Milestone
from progress.models import ProgressUpdate, Notification
from monitoring.services import BridgeCalculationService

# ----------------------------------------------------
# AUTHENTICATION & REGISTRATION VIEWS
# ----------------------------------------------------
def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        u = request.POST.get('username', '').strip()
        e = request.POST.get('email', '').strip()
        p = request.POST.get('password', '')
        cp = request.POST.get('confirm_password', '')
        fn = request.POST.get('first_name', '').strip()
        ln = request.POST.get('last_name', '').strip()
        role = request.POST.get('role', 'INSPECTOR')
        dept = request.POST.get('department', '').strip()
        desig = request.POST.get('designation', '').strip()

        if not u or not e:
            messages.error(request, "Username and email are required.")
            return render(request, 'auth/signup.html')

        if p != cp:
            messages.error(request, "Passwords do not match!")
            return render(request, 'auth/signup.html')

        if len(p) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
            return render(request, 'auth/signup.html')

        if User.objects.filter(username__iexact=u).exists():
            messages.error(request, f"Username '{u}' is already taken.")
            return render(request, 'auth/signup.html')

        if User.objects.filter(email__iexact=e).exists():
            messages.error(request, f"An account with email '{e}' already exists.")
            return render(request, 'auth/signup.html')

        # Create user in PostgreSQL
        user = User.objects.create_user(
            username=u,
            email=e,
            password=p,
            first_name=fn,
            last_name=ln,
            role=role,
            department=dept,
            designation=desig
        )
        if role == 'ADMIN':
            user.is_staff = True
            user.save()

        # Log in newly registered user immediately
        auth_login(request, user)
        messages.success(request, f"Welcome to InfraBridge, {user.first_name or user.username}! Your account has been registered.")
        return redirect('dashboard')

    return render(request, 'auth/signup.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            auth_login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password. Check credentials.")
    
    return render(request, 'auth/login.html')

def logout_view(request):
    auth_logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')

# ----------------------------------------------------
# DASHBOARD VIEW & REAL-TIME JSON REFRESH
# ----------------------------------------------------
@login_required
def dashboard_view(request):
    as_of = request.GET.get('as_of_date')
    as_of_date_obj = BridgeCalculationService.parse_date(as_of)
    as_of_str = str(as_of_date_obj)

    # --- Role-based data scoping ---
    # ADMIN → sees everything
    # MANAGER → sees projects they manage or are a team member of
    # INSPECTOR → sees only projects containing their assigned activities
    if request.user.role == 'ADMIN':
        projects = Project.objects.all().select_related('manager')
        activities = Activity.objects.all().select_related('project', 'assigned_to')
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        visible_ids = managed_ids | team_ids
        projects = Project.objects.filter(id__in=visible_ids).select_related('manager')
        activities = Activity.objects.filter(project_id__in=visible_ids).select_related('project', 'assigned_to')
    else:  # INSPECTOR
        activities = Activity.objects.filter(assigned_to=request.user).select_related('project', 'assigned_to')
        proj_ids = set(activities.values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=proj_ids).select_related('manager')

    # Project metrics calculation
    project_metrics = [BridgeCalculationService.calculate_project_metrics(p, as_of_str) for p in projects]

    total_projects = len(projects)
    active_projects = sum(1 for m in project_metrics if m['status'] in ['IN_PROGRESS', 'PLANNED'])
    completed_projects = sum(1 for m in project_metrics if m['status'] == 'COMPLETED')
    delayed_projects = sum(1 for m in project_metrics if m['status'] == 'DELAYED')

    avg_completion = 0.0
    if project_metrics:
        avg_completion = round(sum(m['actual_progress'] for m in project_metrics) / len(project_metrics), 1)

    # Activity Metrics
    activity_metrics = [BridgeCalculationService.get_activity_bridge_metrics(a, as_of_str) for a in activities]

    status_counts = {
        'ON_TRACK': sum(1 for a in activity_metrics if a['status'] == 'ON_TRACK'),
        'AHEAD': sum(1 for a in activity_metrics if a['status'] == 'AHEAD'),
        'DELAYED': sum(1 for a in activity_metrics if a['status'] == 'DELAYED'),
        'COMPLETED': sum(1 for a in activity_metrics if a['status'] == 'COMPLETED'),
        'NOT_STARTED': sum(1 for a in activity_metrics if a['status'] == 'NOT_STARTED'),
    }

    # Recent updates — scoped by role
    if request.user.role == 'ADMIN':
        recent_updates = ProgressUpdate.objects.select_related('activity', 'activity__project', 'submitted_by').order_by('-update_date', '-created_at')[:8]
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        visible_ids = managed_ids | team_ids
        recent_updates = ProgressUpdate.objects.filter(activity__project_id__in=visible_ids).select_related('activity', 'activity__project', 'submitted_by').order_by('-update_date', '-created_at')[:8]
    else:  # INSPECTOR — only own submissions
        recent_updates = ProgressUpdate.objects.filter(submitted_by=request.user).select_related('activity', 'activity__project', 'submitted_by').order_by('-update_date', '-created_at')[:8]

    context = {
        'as_of_date': as_of_str,
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'delayed_projects': delayed_projects,
        'avg_completion': avg_completion,
        'total_activities': len(activities),
        'project_metrics': project_metrics,
        'status_counts': status_counts,
        'recent_updates': recent_updates,
    }
    return render(request, 'monitoring/dashboard.html', context)

# ----------------------------------------------------
# PROJECTS: FULL CRUD & TEAM ASSIGNMENT
# ----------------------------------------------------
@login_required
def projects_list_view(request):
    as_of = request.GET.get('as_of_date')
    search = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '').strip()

    # Role-based scoping
    if request.user.role == 'ADMIN':
        projects = Project.objects.all().select_related('manager').prefetch_related('team_members__user')
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        visible_ids = managed_ids | team_ids
        projects = Project.objects.filter(id__in=visible_ids).select_related('manager').prefetch_related('team_members__user')
    else:  # INSPECTOR — sees projects of their assigned activities
        proj_ids = set(Activity.objects.filter(assigned_to=request.user).values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=proj_ids).select_related('manager').prefetch_related('team_members__user')

    if search:
        projects = projects.filter(Q(name__icontains=search) | Q(project_code__icontains=search) | Q(location__icontains=search))
    if status_filter:
        projects = projects.filter(status=status_filter)

    items = []
    for p in projects:
        m = BridgeCalculationService.calculate_project_metrics(p, as_of)
        items.append({
            'project': p,
            'metrics': m,
            'teams': p.team_members.all()
        })

    managers = User.objects.filter(role__in=['ADMIN', 'MANAGER'])
    all_users = User.objects.all().order_by('first_name', 'username')

    context = {
        'items': items,
        'search': search,
        'status_filter': status_filter,
        'managers': managers,
        'all_users': all_users,
    }
    return render(request, 'projects/list.html', context)

@login_required
def project_create_view(request):
    if request.method == 'POST':
        code = request.POST.get('project_code', '').strip().upper()
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()
        loc = request.POST.get('location', '').strip()
        start = request.POST.get('start_date')
        end = request.POST.get('expected_completion_date')
        budget = request.POST.get('budget') or 0.0
        mgr_id = request.POST.get('manager')

        if Project.objects.filter(project_code=code).exists():
            messages.error(request, f"Project code '{code}' already exists! Choose a unique code.")
            return redirect('projects_list')

        mgr = User.objects.filter(id=mgr_id).first() if mgr_id else None

        Project.objects.create(
            project_code=code,
            name=name,
            description=desc,
            location=loc,
            start_date=start,
            expected_completion_date=end,
            budget=float(budget),
            manager=mgr,
            status='PLANNED'
        )
        messages.success(request, f"Project '{name}' was created successfully!")
        return redirect('projects_list')
    
    return redirect('projects_list')

@login_required
def project_edit_view(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        project.name = request.POST.get('name', project.name).strip()
        project.description = request.POST.get('description', project.description).strip()
        project.location = request.POST.get('location', project.location).strip()
        project.start_date = request.POST.get('start_date', project.start_date)
        project.expected_completion_date = request.POST.get('expected_completion_date', project.expected_completion_date)
        budget = request.POST.get('budget')
        if budget:
            project.budget = float(budget)
        mgr_id = request.POST.get('manager')
        if mgr_id:
            project.manager = User.objects.filter(id=mgr_id).first()
        status_val = request.POST.get('status')
        if status_val:
            project.status = status_val
        project.save()
        messages.success(request, f"Project '{project.project_code}' updated successfully.")
        return redirect('projects_list')

    managers = User.objects.filter(role__in=['ADMIN', 'MANAGER'])
    return render(request, 'projects/edit.html', {'project': project, 'managers': managers})

@login_required
def project_delete_view(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        code = project.project_code
        project.delete()
        messages.success(request, f"Project '{code}' and all related activities were deleted.")
        return redirect('projects_list')
    return redirect('projects_list')

@login_required
def project_assign_member_view(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        role_in_proj = request.POST.get('role_in_project', 'SITE_ENGINEER')
        u = get_object_or_404(User, id=user_id)
        team_obj, created = ProjectTeam.objects.get_or_create(
            project=project,
            user=u,
            defaults={'role_in_project': role_in_proj}
        )
        if not created:
            team_obj.role_in_project = role_in_proj
            team_obj.save()
            messages.info(request, f"Updated role for {u.username} in {project.project_code}.")
        else:
            messages.success(request, f"Assigned {u.username} to {project.project_code}.")
    return redirect('projects_list')

@login_required
def project_remove_member_view(request, project_id, user_id):
    ProjectTeam.objects.filter(project_id=project_id, user_id=user_id).delete()
    messages.success(request, "Team member removed from project.")
    return redirect('projects_list')

# ----------------------------------------------------
# SCHEDULES: FULL CRUD & DEPENDENCY LINKING
# ----------------------------------------------------
@login_required
def schedules_view(request):
    project_id = request.GET.get('project')

    # Role-based scoping for project list in sidebar
    if request.user.role == 'ADMIN':
        projects = Project.objects.all()
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=managed_ids | team_ids)
    else:  # INSPECTOR
        proj_ids = set(Activity.objects.filter(assigned_to=request.user).values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=proj_ids)

    selected_project = None
    if project_id:
        selected_project = Project.objects.filter(id=project_id).first()
    if not selected_project and projects.exists():
        selected_project = projects.first()

    activities_with_metrics = []
    milestones = []
    if selected_project:
        acts = selected_project.activities.all().select_related('assigned_to').prefetch_related('dependencies__depends_on')
        for act in acts:
            m = BridgeCalculationService.get_activity_bridge_metrics(act)
            activities_with_metrics.append({
                'activity': act,
                'metrics': m,
                'dependencies': act.dependencies.all()
            })
        milestones = selected_project.milestones.all().order_by('target_date')

    users = User.objects.all().order_by('first_name', 'username')

    context = {
        'projects': projects,
        'selected_project': selected_project,
        'activities': activities_with_metrics,
        'milestones': milestones,
        'users': users,
    }
    return render(request, 'schedules/schedule.html', context)

@login_required
def activity_create_view(request):
    if request.method == 'POST':
        proj_id = request.POST.get('project')
        code = request.POST.get('activity_code', '').strip().upper()
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()
        start = request.POST.get('planned_start_date')
        end = request.POST.get('planned_end_date')
        assigned_to_id = request.POST.get('assigned_to')
        priority = request.POST.get('priority', 'MEDIUM')
        weightage = request.POST.get('weightage', 1.0)
        depends_on_id = request.POST.get('depends_on')

        proj = get_object_or_404(Project, id=proj_id)
        
        if Activity.objects.filter(project=proj, activity_code=code).exists():
            messages.error(request, f"Activity code '{code}' already exists in this project!")
            return redirect(f"{reverse('schedules')}?project={proj.id}")

        assigned_user = User.objects.filter(id=assigned_to_id).first() if assigned_to_id else None

        new_act = Activity.objects.create(
            project=proj,
            activity_code=code,
            name=name,
            description=desc,
            planned_start_date=start,
            planned_end_date=end,
            assigned_to=assigned_user,
            priority=priority,
            weightage=float(weightage)
        )

        if depends_on_id:
            dep_act = Activity.objects.filter(id=depends_on_id, project=proj).first()
            if dep_act:
                ActivityDependency.objects.create(
                    activity=new_act,
                    depends_on=dep_act,
                    dependency_type='FS',
                    lag_days=0
                )

        messages.success(request, f"Activity '{code} - {name}' added to schedule.")
        return redirect(f"{reverse('schedules')}?project={proj.id}")

    return redirect('schedules')

@login_required
def activity_edit_view(request, activity_id):
    act = get_object_or_404(Activity, id=activity_id)
    if request.method == 'POST':
        act.name = request.POST.get('name', act.name).strip()
        act.description = request.POST.get('description', act.description).strip()
        act.planned_start_date = request.POST.get('planned_start_date', act.planned_start_date)
        act.planned_end_date = request.POST.get('planned_end_date', act.planned_end_date)
        assigned_id = request.POST.get('assigned_to')
        act.assigned_to = User.objects.filter(id=assigned_id).first() if assigned_id else None
        act.priority = request.POST.get('priority', act.priority)
        act.weightage = float(request.POST.get('weightage', act.weightage))
        act.save()
        messages.success(request, f"Activity '{act.activity_code}' updated successfully.")
        return redirect(f"{reverse('schedules')}?project={act.project_id}")

    users = User.objects.all().order_by('first_name', 'username')
    return render(request, 'schedules/edit_activity.html', {'activity': act, 'users': users})

@login_required
def activity_delete_view(request, activity_id):
    act = get_object_or_404(Activity, id=activity_id)
    proj_id = act.project_id
    code = act.activity_code
    act.delete()
    messages.success(request, f"Activity '{code}' deleted.")
    return redirect(f"{reverse('schedules')}?project={proj_id}")

@login_required
def milestone_create_view(request):
    if request.method == 'POST':
        proj_id = request.POST.get('project')
        name = request.POST.get('name', '').strip()
        target = request.POST.get('target_date')
        proj = get_object_or_404(Project, id=proj_id)
        Milestone.objects.create(project=proj, name=name, target_date=target)
        messages.success(request, f"Milestone '{name}' added.")
        return redirect(f"{reverse('schedules')}?project={proj.id}")
    return redirect('schedules')

@login_required
def milestone_toggle_view(request, milestone_id):
    m = get_object_or_404(Milestone, id=milestone_id)
    m.is_achieved = not m.is_achieved
    if m.is_achieved:
        m.achieved_date = date.today()
    else:
        m.achieved_date = None
    m.save()
    messages.info(request, f"Milestone '{m.name}' status toggled.")
    return redirect(f"{reverse('schedules')}?project={m.project_id}")

# ----------------------------------------------------
# PROGRESS UPDATES & REVIEW QUEUE WORKFLOW
# ----------------------------------------------------
@login_required
def progress_view(request):
    if request.method == 'POST':
        act_id = request.POST.get('activity')
        date_str = request.POST.get('update_date')
        pct = request.POST.get('completion_percentage')
        work_desc = request.POST.get('work_completed_description', '').strip()
        issues = request.POST.get('issues_encountered', '').strip()
        remarks = request.POST.get('remarks', '').strip()
        photo_url = request.POST.get('photo_url', '').strip()

        activity = get_object_or_404(Activity, id=act_id)

        # Non-managers submit as PENDING, Admins & PMs auto-approve
        default_status = 'APPROVED' if request.user.role in ['ADMIN', 'MANAGER'] else 'PENDING'

        ProgressUpdate.objects.create(
            activity=activity,
            update_date=date_str,
            completion_percentage=float(pct),
            work_completed_description=work_desc,
            issues_encountered=issues,
            remarks=remarks,
            photo_url=photo_url,
            submitted_by=request.user,
            review_status=default_status
        )
        msg = f"Progress update of {pct}% logged for {activity.activity_code}!"
        if default_status == 'PENDING':
            msg += " (Queued for Project Manager Review)"
        messages.success(request, msg)
        return redirect('progress')

    status_filter = request.GET.get('review_status')
    updates = ProgressUpdate.objects.select_related('activity', 'activity__project', 'submitted_by', 'reviewed_by').order_by('-update_date', '-id')
    if status_filter:
        updates = updates.filter(review_status=status_filter)

    # Inspectors only see their own submissions; Admins/Managers see all
    if request.user.role == 'INSPECTOR':
        updates = updates.filter(submitted_by=request.user)

    # Activities dropdown: scoped by role too
    if request.user.role == 'ADMIN':
        activities = Activity.objects.all().select_related('project')
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        activities = Activity.objects.filter(project_id__in=managed_ids | team_ids).select_related('project')
    else:  # INSPECTOR — can only submit updates for their assigned activities
        activities = Activity.objects.filter(assigned_to=request.user).select_related('project')

    context = {
        'updates': updates,
        'activities': activities,
        'status_filter': status_filter,
        'today': str(date.today())
    }
    return render(request, 'progress/updates.html', context)

@login_required
def progress_review_view(request, update_id):
    update_obj = get_object_or_404(ProgressUpdate, id=update_id)
    if request.method == 'POST':
        action = request.POST.get('action') # 'APPROVED' or 'REJECTED'
        remarks = request.POST.get('review_remarks', '')
        if action in ['APPROVED', 'REJECTED']:
            update_obj.review_status = action
            update_obj.review_remarks = remarks
            update_obj.reviewed_by = request.user
            update_obj.reviewed_at = timezone.now()
            update_obj.save()
            messages.success(request, f"Update #{update_obj.id} marked as {action}.")
        return redirect('progress')
    return redirect('progress')

# ----------------------------------------------------
# MONITORING & VARIANCE ANALYSIS MATRIX
# ----------------------------------------------------
@login_required
def monitoring_view(request):
    as_of = request.GET.get('as_of_date')
    project_id = request.GET.get('project')
    status_filter = request.GET.get('status')
    search = request.GET.get('search', '').lower().strip()

    as_of_date = str(BridgeCalculationService.parse_date(as_of))

    # Role-based scoping
    if request.user.role == 'ADMIN':
        projects = Project.objects.all()
        activities = Activity.objects.all().select_related('project', 'assigned_to').prefetch_related('progress_updates')
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        visible_ids = managed_ids | team_ids
        projects = Project.objects.filter(id__in=visible_ids)
        activities = Activity.objects.filter(project_id__in=visible_ids).select_related('project', 'assigned_to').prefetch_related('progress_updates')
    else:  # INSPECTOR
        activities = Activity.objects.filter(assigned_to=request.user).select_related('project', 'assigned_to').prefetch_related('progress_updates')
        proj_ids = set(activities.values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=proj_ids)

    if project_id:
        activities = activities.filter(project_id=project_id)

    matrix = []
    for act in activities:
        m = BridgeCalculationService.get_activity_bridge_metrics(act, as_of_date)
        if status_filter and m['status'] != status_filter:
            continue
        if search:
            if not (search in m['activity_name'].lower() or search in m['activity_code'].lower() or search in m['project_name'].lower() or search in m['assigned_to_name'].lower()):
                continue
        matrix.append(m)

    # Sort: delayed first, then lowest variance
    matrix.sort(key=lambda x: (0 if x['status'] == 'DELAYED' else 1, x['variance']))

    context = {
        'as_of_date': as_of_date,
        'projects': projects,
        'selected_project': project_id,
        'selected_status': status_filter,
        'search': search,
        'matrix': matrix,
    }
    return render(request, 'monitoring/bridge_matrix.html', context)

# ----------------------------------------------------
# REPORTS & ANALYTICS VIEW
# ----------------------------------------------------
@login_required
def reports_view(request):
    as_of = request.GET.get('as_of_date')
    as_of_date = str(BridgeCalculationService.parse_date(as_of))

    # Role-based scoping
    if request.user.role == 'ADMIN':
        projects = Project.objects.all()
    elif request.user.role == 'MANAGER':
        managed_ids = set(Project.objects.filter(manager=request.user).values_list('id', flat=True))
        team_ids = set(request.user.project_assignments.values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=managed_ids | team_ids)
    else:  # INSPECTOR
        proj_ids = set(Activity.objects.filter(assigned_to=request.user).values_list('project_id', flat=True))
        projects = Project.objects.filter(id__in=proj_ids)

    project_reports = [BridgeCalculationService.calculate_project_metrics(p, as_of_date) for p in projects]

    context = {
        'as_of_date': as_of_date,
        'project_reports': project_reports,
        'projects': projects,
    }
    return render(request, 'reports/reports.html', context)

# ----------------------------------------------------
# PROFILE VIEW
# ----------------------------------------------------
@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        fn = request.POST.get('first_name', '').strip()
        ln = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        role = request.POST.get('role', user.role)
        dept = request.POST.get('department', '').strip()
        desig = request.POST.get('designation', '').strip()
        phone = request.POST.get('phone_number', '').strip()
        new_pw = request.POST.get('new_password', '')
        confirm_pw = request.POST.get('confirm_new_password', '')

        # Validate email uniqueness (excluding current user)
        if User.objects.filter(email=email).exclude(id=user.id).exists():
            messages.error(request, f"Email '{email}' is already in use by another account.")
            return redirect('profile')

        user.first_name = fn
        user.last_name = ln
        user.email = email
        if role in dict(User.Role.choices):
            user.role = role
            user.is_staff = (role == 'ADMIN')
        user.department = dept
        user.designation = desig
        user.phone_number = phone

        if new_pw:
            if new_pw != confirm_pw:
                messages.error(request, "New passwords do not match!")
                return redirect('profile')
            if len(new_pw) < 6:
                messages.error(request, "Password must be at least 6 characters.")
                return redirect('profile')
            user.set_password(new_pw)
            user.save()
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user)
            messages.success(request, "Profile and password updated successfully!")
        else:
            user.save()
            messages.success(request, "Profile updated successfully!")

        return redirect('profile')

    # Stats for profile summary
    submitted_count = user.submitted_updates.count()
    assigned_activities_count = user.assigned_activities.count()
    project_ids = set(user.assigned_activities.values_list('project_id', flat=True))
    project_ids.update(user.managed_projects.values_list('id', flat=True))
    project_ids.update(user.project_assignments.values_list('project_id', flat=True))
    project_count = len(project_ids)

    return render(request, 'accounts/profile.html', {
        'submitted_count': submitted_count,
        'assigned_activities_count': assigned_activities_count,
        'project_count': project_count,
        'role_choices': User.Role.choices,
    })


# ----------------------------------------------------
# TEAMS / USERS VIEW
# ----------------------------------------------------
@login_required
def teams_view(request):
    role_filter = request.GET.get('role', '')
    users = User.objects.all().order_by('id')
    if role_filter:
        users = users.filter(role=role_filter)
    return render(request, 'teams/teams.html', {'users': users, 'role_filter': role_filter})
