from django.urls import path
from apps.views import *

urlpatterns = [
    path('', LandingTemplateView.as_view(), name='landing'),

    # Auth
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', MyLoginView.as_view(), name='login'),
    path('logout/', logout_view, name='logout'),
    path('verify/<str:email>/', verify_email_view, name='verify'),

    # Admin
    path('dashboard/', AdminDashboardView.as_view(), name='admin_dashboard'),
    path('dashboard/add-problem/', ProblemCreateView.as_view(), name='add_problem'),
    path('dashboard/add-testcase/', TestCaseCreateView.as_view(), name='add_testcase'),
    path('dashboard/add-category/', CategoryCreateView.as_view(), name='add_category'),
    path('dashboard/category/delete/<int:id>/', CategoryDeleteView.as_view(), name='delete_category'),
    path('dashboard/category/edit/<int:id>/', CategoryUpdateView.as_view(), name='edit_category'),
    path('dashboard/problem/delete/<int:id>/', ProblemDeleteView.as_view(), name='delete_problem'),
    path('dashboard/problem/edit/<int:id>/', ProblemUpdateView.as_view(), name='edit_problem'),
    path('dashboard/user/delete/<int:id>/', UserDeleteView.as_view(), name='delete_user'),
    path('dashboard/edit_testcase/<int:id>/', TestcaseUpdateView.as_view(), name='edit_testcase'),
    path('dashboard/delete_testcase/<int:id>/', TestcaseDeleteView.as_view(), name='delete_testcase'),

    # User
    path('account/', AccountCategoryView.as_view(), name='account'),
    path('category/<int:pk>/', CategoryProblemsView.as_view(), name='category_detail'),
    path('problem/<int:pk>/', ProblemDetailView.as_view(), name='problem_detail'),
    path('profile/delete/<int:id>/', UserDeleteView.as_view(), name='delete_account'),
    path('profile/update/', ProfileUpdateView.as_view(), name='update_profile'),
]