from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from projects.models import Project, ProjectTeam
from schedules.models import Activity, ActivityDependency, Milestone
from progress.models import ProgressUpdate, Notification

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds realistic infrastructure project monitoring demo data'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Clearing existing data...'))
        ProgressUpdate.objects.all().delete()
        ActivityDependency.objects.all().delete()
        Activity.objects.all().delete()
        Milestone.objects.all().delete()
        ProjectTeam.objects.all().delete()
        Project.objects.all().delete()
        Notification.objects.all().delete()
        User.objects.exclude(is_superuser=True).delete()

        self.stdout.write(self.style.NOTICE('Creating user accounts for each role...'))

        # 1. Administrator
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@inframonitor.org',
                'first_name': 'Eleanor',
                'last_name': 'Vance',
                'role': 'ADMIN',
                'department': 'Executive Project Directorate',
                'designation': 'Chief Infrastructure Director',
                'is_staff': True,
                'is_superuser': True
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()

        # 2. Project Managers
        pm1, _ = User.objects.get_or_create(
            username='pm_rajesh',
            defaults={
                'email': 'rajesh.kumar@inframonitor.org',
                'first_name': 'Rajesh',
                'last_name': 'Kumar',
                'role': 'MANAGER',
                'department': 'Civil Engineering & Transit',
                'designation': 'Senior Project Manager'
            }
        )
        pm1.set_password('pm123')
        pm1.save()

        pm2, _ = User.objects.get_or_create(
            username='pm_sarah',
            defaults={
                'email': 'sarah.jenkins@inframonitor.org',
                'first_name': 'Sarah',
                'last_name': 'Jenkins',
                'role': 'MANAGER',
                'department': 'Highways & Expressways',
                'designation': 'Principal Program Lead'
            }
        )
        pm2.set_password('pm123')
        pm2.save()

        # 3. Field Engineers / Site Inspectors
        inspector1, _ = User.objects.get_or_create(
            username='site_arun',
            defaults={
                'email': 'arun.patel@inframonitor.org',
                'first_name': 'Arun',
                'last_name': 'Patel',
                'role': 'INSPECTOR',
                'department': 'Site Supervision',
                'designation': 'Lead Structural Site Engineer'
            }
        )
        inspector1.set_password('site123')
        inspector1.save()

        inspector2, _ = User.objects.get_or_create(
            username='site_meera',
            defaults={
                'email': 'meera.sharma@inframonitor.org',
                'first_name': 'Meera',
                'last_name': 'Sharma',
                'role': 'INSPECTOR',
                'department': 'Quality Assurance & Safety',
                'designation': 'Senior QA/QC Site Inspector'
            }
        )
        inspector2.set_password('site123')
        inspector2.save()

        self.stdout.write(self.style.SUCCESS('Created Users successfully:'))
        self.stdout.write(' - admin / admin123 (Project Administrator)')
        self.stdout.write(' - pm_rajesh / pm123 (Project Manager)')
        self.stdout.write(' - pm_sarah / pm123 (Project Manager)')
        self.stdout.write(' - site_arun / site123 (Site Engineer)')
        self.stdout.write(' - site_meera / site123 (QA/QC Inspector)')

        # Today's reference anchor date
        today = date.today()

        # ----------------------------------------------------
        # PROJECT 1: Metro Rail Corridor Expansion (Phase 2B)
        # ----------------------------------------------------
        p1 = Project.objects.create(
            project_code='METRO-2B-BLR',
            name='Metro Rail Corridor Elevated Viaduct (Phase 2B)',
            description='Construction of 18.5 km elevated double-track viaduct with 12 intermediate transit stations and traction power sub-stations.',
            location='Outer Ring Road, Bengaluru',
            manager=pm1,
            start_date=today - timedelta(days=90),
            expected_completion_date=today + timedelta(days=180),
            budget=485000000.00,
            status='IN_PROGRESS'
        )

        ProjectTeam.objects.create(project=p1, user=inspector1, role_in_project='SITE_ENGINEER')
        ProjectTeam.objects.create(project=p1, user=inspector2, role_in_project='QUALITY_INSPECTOR')

        # Milestones
        m1_1 = Milestone.objects.create(project=p1, name='Geotechnical Survey & Utility Diversion', target_date=today - timedelta(days=50), is_achieved=True, achieved_date=today - timedelta(days=52))
        m1_2 = Milestone.objects.create(project=p1, name='Piling & Substructure Completion', target_date=today + timedelta(days=20), is_achieved=False)
        m1_3 = Milestone.objects.create(project=p1, name='Superstructure Girder Launching', target_date=today + timedelta(days=120), is_achieved=False)

        # Activities for P1
        # Act 1: Geotechnical Survey (COMPLETED on time)
        a1_1 = Activity.objects.create(
            project=p1,
            activity_code='MTR-GEO-01',
            name='Geotechnical Borehole Investigation & Soil Profiling',
            description='Deep core drilling and lab testing for foundation bedrock depth across 45 pier points.',
            planned_start_date=today - timedelta(days=90),
            planned_end_date=today - timedelta(days=60),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=1.5
        )
        ProgressUpdate.objects.create(
            activity=a1_1,
            update_date=today - timedelta(days=62),
            completion_percentage=100.0,
            work_completed_description='Completed all 45 borehole logs and lab CBR analysis reports approved by structural consultant.',
            submitted_by=inspector1,
            review_status='APPROVED'
        )

        # Act 2: Underground Utility Diversion (COMPLETED)
        a1_2 = Activity.objects.create(
            project=p1,
            activity_code='MTR-UTL-02',
            name='Underground Gas & Optical Fiber Cable Diversion',
            description='Shifting high-pressure gas pipelines and municipal fiber conduits clear of pile foundation rigs.',
            planned_start_date=today - timedelta(days=70),
            planned_end_date=today - timedelta(days=35),
            assigned_to=inspector2,
            priority='CRITICAL',
            weightage=2.0
        )
        ProgressUpdate.objects.create(
            activity=a1_2,
            update_date=today - timedelta(days=35),
            completion_percentage=100.0,
            work_completed_description='Diversion lines tested, pressurized, and approved by GAIL and BBMP municipal authorities.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        # Act 3: Cast-in-Situ Pier Piling Rig Operations (DELAYED: planned ~80%, actual 50%)
        a1_3 = Activity.objects.create(
            project=p1,
            activity_code='MTR-PIL-03',
            name='Cast-in-Situ Pier Foundation Piling (Piers 101 to 140)',
            description='1200mm diameter reinforced concrete bored piles to socket into hard granite rock.',
            planned_start_date=today - timedelta(days=40),
            planned_end_date=today + timedelta(days=10),
            assigned_to=inspector1,
            priority='CRITICAL',
            weightage=3.5
        )
        ProgressUpdate.objects.create(
            activity=a1_3,
            update_date=today - timedelta(days=20),
            completion_percentage=30.0,
            work_completed_description='Piling completed up to Pier 112. Encountered high water table near station junction.',
            issues_encountered='Groundwater ingress required bentonite slurry stabilization.',
            submitted_by=inspector1,
            review_status='APPROVED'
        )
        ProgressUpdate.objects.create(
            activity=a1_3,
            update_date=today - timedelta(days=2),
            completion_percentage=50.0,
            work_completed_description='Concrete pouring ongoing at Pier 120. Piling rig 2 hydraulics broke down causing delay.',
            issues_encountered='Hydraulic pump replacement pending from supplier; work running with single rig.',
            remarks='Need additional mobilization of secondary drilling rig to recover schedule.',
            submitted_by=inspector1,
            review_status='APPROVED'
        )

        # Act 4: Pier Cap & Pier Column Concreting (ON TRACK: planned ~40%, actual 42%)
        a1_4 = Activity.objects.create(
            project=p1,
            activity_code='MTR-COL-04',
            name='Pier Column & Pier Cap Shuttering and Concreting',
            description='Reinforced column forms with M50 grade self-compacting concrete.',
            planned_start_date=today - timedelta(days=20),
            planned_end_date=today + timedelta(days=30),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=3.0
        )
        ProgressUpdate.objects.create(
            activity=a1_4,
            update_date=today - timedelta(days=1),
            completion_percentage=42.0,
            work_completed_description='Completed shuttering and curing of columns up to Pier 110. Rebar alignment verified by QA.',
            submitted_by=inspector1,
            review_status='APPROVED'
        )

        # Act 5: Precast Segment Casting Yard Fabrication (AHEAD: planned 30%, actual 45%)
        a1_5 = Activity.objects.create(
            project=p1,
            activity_code='MTR-SEG-05',
            name='Precast Box-Girder Segments Fabrication at Yard',
            description='Casting 450 segmental box girders in dedicated casting yard with steam curing.',
            planned_start_date=today - timedelta(days=30),
            planned_end_date=today + timedelta(days=70),
            assigned_to=inspector2,
            priority='MEDIUM',
            weightage=2.5
        )
        ProgressUpdate.objects.create(
            activity=a1_5,
            update_date=today - timedelta(days=1),
            completion_percentage=45.0,
            work_completed_description='202 segments cast and post-tensioned ahead of schedule due to double shift operations.',
            remarks='Excellent production rate in casting yard; storage area organized for transport.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        # Act 6: Launching Girder Assembly (NOT STARTED)
        a1_6 = Activity.objects.create(
            project=p1,
            activity_code='MTR-LNC-06',
            name='Launching Gantry Erection and Load Testing',
            description='Assembling 120-tonne launching gantry over pier 101-102 for span erection.',
            planned_start_date=today + timedelta(days=15),
            planned_end_date=today + timedelta(days=45),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=2.0
        )

        # Task Dependencies
        ActivityDependency.objects.create(activity=a1_2, depends_on=a1_1, dependency_type='FS', lag_days=0)
        ActivityDependency.objects.create(activity=a1_3, depends_on=a1_2, dependency_type='FS', lag_days=2)
        ActivityDependency.objects.create(activity=a1_4, depends_on=a1_3, dependency_type='SS', lag_days=10)
        ActivityDependency.objects.create(activity=a1_6, depends_on=a1_4, dependency_type='FS', lag_days=5)

        # ----------------------------------------------------
        # PROJECT 2: Golden Quadrilateral Expressway Bypass
        # ----------------------------------------------------
        p2 = Project.objects.create(
            project_code='EXP-NH-48',
            name='National Highway 6-Lane Access-Controlled Bypass',
            description='Greenfield 42 km highway segment with 4 grade separators, 2 river bridges, and intelligent tolling infrastructure.',
            location='NH-48 Section IV, Pune-Kolhapur',
            manager=pm2,
            start_date=today - timedelta(days=120),
            expected_completion_date=today + timedelta(days=120),
            budget=620000000.00,
            status='IN_PROGRESS'
        )

        ProjectTeam.objects.create(project=p2, user=inspector1, role_in_project='SITE_ENGINEER')
        ProjectTeam.objects.create(project=p2, user=inspector2, role_in_project='SAFETY_OFFICER')

        m2_1 = Milestone.objects.create(project=p2, name='Right of Way Clearing & Earthworks', target_date=today - timedelta(days=40), is_achieved=True, achieved_date=today - timedelta(days=38))
        m2_2 = Milestone.objects.create(project=p2, name='Granular Sub-Base & WMM Layers', target_date=today + timedelta(days=30), is_achieved=False)
        m2_3 = Milestone.objects.create(project=p2, name='Dense Bituminous Macadam (DBM) Paving', target_date=today + timedelta(days=90), is_achieved=False)

        # Activities for P2
        # Act 1: Embankment Earthworks (COMPLETED)
        a2_1 = Activity.objects.create(
            project=p2,
            activity_code='HW-EMB-01',
            name='Subgrade Compaction and Embankment Filling',
            description='Placement of certified gravel embankment compacted to 98% modified proctor density.',
            planned_start_date=today - timedelta(days=120),
            planned_end_date=today - timedelta(days=50),
            assigned_to=inspector2,
            priority='HIGH',
            weightage=2.5
        )
        ProgressUpdate.objects.create(
            activity=a2_1,
            update_date=today - timedelta(days=52),
            completion_percentage=100.0,
            work_completed_description='Entire 42km subgrade embankment compacted and nuclear density gauge tests verified.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        # Act 2: Granular Sub-base (GSB) Layer Laying (ON TRACK: planned ~80%, actual 82%)
        a2_2 = Activity.objects.create(
            project=p2,
            activity_code='HW-GSB-02',
            name='Granular Sub-Base (GSB) Spreading and Compaction',
            description='Graded aggregate 200mm thickness subbase layer laid using motor graders and tandem rollers.',
            planned_start_date=today - timedelta(days=50),
            planned_end_date=today + timedelta(days=10),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=3.0
        )
        ProgressUpdate.objects.create(
            activity=a2_2,
            update_date=today - timedelta(days=3),
            completion_percentage=82.0,
            work_completed_description='34.5 km of GSB laid and rolled. Level checks confirm compliance with MoRTH standards.',
            submitted_by=inspector1,
            review_status='APPROVED'
        )

        # Act 3: Major River Bridge Substructure (DELAYED: planned 70%, actual 40%)
        a2_3 = Activity.objects.create(
            project=p2,
            activity_code='HW-BRG-03',
            name='Krishna River Bridge Pier Concreting & Well Foundations',
            description='Deep caisson well foundations in riverbed for 8-span continuous deck bridge.',
            planned_start_date=today - timedelta(days=60),
            planned_end_date=today + timedelta(days=25),
            assigned_to=inspector2,
            priority='CRITICAL',
            weightage=4.0
        )
        ProgressUpdate.objects.create(
            activity=a2_3,
            update_date=today - timedelta(days=4),
            completion_percentage=40.0,
            work_completed_description='Well sinking halted at Pier 4 due to submerged granite boulder obstruction.',
            issues_encountered='Pneumatic rock breakers deployed; heavy river currents delayed underwater diving inspections.',
            remarks='Projected 20 days behind schedule. Emergency coordination with hydraulic blasting specialist.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        # Act 4: Bituminous Concrete Surface Course (NOT STARTED)
        a2_4 = Activity.objects.create(
            project=p2,
            activity_code='HW-BIT-04',
            name='Dense Bituminous Macadam (DBM) & Wearing Course',
            description='Hot-mix asphalt paving using sensor pavers for 40mm wearing layer.',
            planned_start_date=today + timedelta(days=25),
            planned_end_date=today + timedelta(days=105),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=3.5
        )

        ActivityDependency.objects.create(activity=a2_2, depends_on=a2_1, dependency_type='FS', lag_days=0)
        ActivityDependency.objects.create(activity=a2_4, depends_on=a2_2, dependency_type='FS', lag_days=15)

        # ----------------------------------------------------
        # PROJECT 3: International Airport Terminal 3 Expansion
        # ----------------------------------------------------
        p3 = Project.objects.create(
            project_code='AIRPORT-T3-EXP',
            name='International Airport Passenger Terminal Pier Expansion',
            description='New 65,000 sqm passenger boarding concourse with 14 aerobridge gates, automated baggage handling, and LEED Gold certification.',
            location='Navi Mumbai International Airport Zone',
            manager=pm1,
            start_date=today - timedelta(days=150),
            expected_completion_date=today - timedelta(days=10),
            actual_completion_date=today - timedelta(days=8),
            budget=920000000.00,
            status='COMPLETED'
        )

        ProjectTeam.objects.create(project=p3, user=inspector2, role_in_project='LEAD')

        a3_1 = Activity.objects.create(
            project=p3,
            activity_code='AIR-STEEL-01',
            name='Structural Steel Roof Truss Fabrication & Erection',
            description='Long-span tubular space frame truss spanning 72m over main departures atrium.',
            planned_start_date=today - timedelta(days=150),
            planned_end_date=today - timedelta(days=80),
            assigned_to=inspector2,
            priority='CRITICAL',
            weightage=4.0
        )
        ProgressUpdate.objects.create(
            activity=a3_1,
            update_date=today - timedelta(days=82),
            completion_percentage=100.0,
            work_completed_description='Roof space trusses torqued and non-destructive ultrasonic weld tests passed 100%.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        a3_2 = Activity.objects.create(
            project=p3,
            activity_code='AIR-FACADE-02',
            name='High-Performance Double Glazed Curtain Wall Facade',
            description='Acoustic-rated blast-resistant glass curtain wall around the perimeter.',
            planned_start_date=today - timedelta(days=85),
            planned_end_date=today - timedelta(days=20),
            assigned_to=inspector2,
            priority='HIGH',
            weightage=3.0
        )
        ProgressUpdate.objects.create(
            activity=a3_2,
            update_date=today - timedelta(days=18),
            completion_percentage=100.0,
            work_completed_description='Facade glazing sealed with weather-tight silicone testing complete.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        a3_3 = Activity.objects.create(
            project=p3,
            activity_code='AIR-BHS-03',
            name='Automated Baggage Handling System Integration',
            description='Installation of high-speed tray sorters, EDS screening machines, and baggage carousels.',
            planned_start_date=today - timedelta(days=40),
            planned_end_date=today - timedelta(days=10),
            assigned_to=inspector2,
            priority='HIGH',
            weightage=3.0
        )
        ProgressUpdate.objects.create(
            activity=a3_3,
            update_date=today - timedelta(days=8),
            completion_percentage=100.0,
            work_completed_description='End-to-end commissioning and dummy luggage stress tests passed IATA requirements.',
            submitted_by=inspector2,
            review_status='APPROVED'
        )

        # ----------------------------------------------------
        # PROJECT 4: Greenfield Solar Power Plant (250 MW)
        # ----------------------------------------------------
        p4 = Project.objects.create(
            project_code='SOLAR-250-RAJ',
            name='250 MW Ultra-Mega Grid-Connected Solar Photovoltaic Plant',
            description='Installation of 480,000 bifacial solar modules with single-axis tracking systems and 220kV grid transmission line.',
            location='Bhadla Solar Park, Rajasthan',
            manager=pm2,
            start_date=today + timedelta(days=10),
            expected_completion_date=today + timedelta(days=210),
            budget=295000000.00,
            status='PLANNED'
        )

        a4_1 = Activity.objects.create(
            project=p4,
            activity_code='SLR-LAND-01',
            name='Land Boundary Fencing and Grader Leveling',
            description='Security fencing around 1,200 acres perimeter and terrain slope grading.',
            planned_start_date=today + timedelta(days=10),
            planned_end_date=today + timedelta(days=45),
            assigned_to=inspector1,
            priority='MEDIUM',
            weightage=2.0
        )

        a4_2 = Activity.objects.create(
            project=p4,
            activity_code='SLR-TRK-02',
            name='Tracker Foundation Pile Ramming',
            description='Galvanized steel C-channel pile driving for single-axis sun tracking arrays.',
            planned_start_date=today + timedelta(days=40),
            planned_end_date=today + timedelta(days=110),
            assigned_to=inspector1,
            priority='HIGH',
            weightage=4.0
        )

        # Add sample notifications
        Notification.objects.create(
            user=pm1,
            title='Schedule Deviation Alert',
            message='Activity "Cast-in-Situ Pier Foundation Piling" under project METRO-2B-BLR has dropped 25% below planned schedule.'
        )
        Notification.objects.create(
            user=pm2,
            title='Critical Delay on Krishna River Bridge',
            message='Progress variance of -30.0% reported on HW-BRG-03 due to underwater obstruction.'
        )
        Notification.objects.create(
            user=inspector1,
            title='New Activity Assigned',
            message='You have been assigned as lead inspector for MTR-PIL-03.'
        )

        self.stdout.write(self.style.SUCCESS('Successfully seeded database with 4 projects, 13 activities, dependencies, milestones, and real progress updates.'))
