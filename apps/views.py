import os
from django.db.models import Q
from django.db.models.aggregates import Count
from redis import Redis
from django.contrib.auth import login, get_user_model, logout
import ssl, random, json
import smtplib
from django.shortcuts import render, redirect, get_object_or_404
from .models import Category, Problem, Solution, Testcase, UserProblemStatus
from django.views.generic import TemplateView, CreateView, View, UpdateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.contrib import messages

User = get_user_model()
rd = Redis()


# ============================= Mixins =================================
class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restrict view to staff/admin users only."""
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

class AdminContextMixin:
    """Shared context data for all admin views — eliminates repetition."""
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_users'] = User.objects.count()
        context['total_problems'] = Problem.objects.count()
        context['total_solved'] = UserProblemStatus.objects.filter(is_solved=True).count()
        context['total_categories'] = Category.objects.count()
        context['categories'] = Category.objects.all()
        context['problems'] = Problem.objects.all()
        context['all_users'] = User.objects.all()
        context['testcases'] = Testcase.objects.select_related('problem', 'problem__category').all()
        context['last_tab'] = self.request.session.get('last_admin_tab', 'show-categories-tab')
        return context


# ============================= Code execution =================================
def check_test_case(code: str, test_cases):
    """Runs user-submitted code against test cases using plain exec."""
    local_vars = {}
    try:
        exec(compile(code, "<string>", "exec"), local_vars)
    except SyntaxError as e:
        return [{"error": f"Syntax Error: {e}"}]
    except Exception as e:
        return [{"error": f"Runtime Error: {e}"}]

    results = []
    for case in test_cases:
        fn = local_vars.get(case.problem.function_name)
        if fn is None:
            results.append({"id": case.id, "status": False, "error": "Function not defined"})
            continue
        try:
            user_val = str(fn(*eval(f"[{case.argument}]"))).replace(" ", "")
            expected_val = str(eval(case.result)).replace(" ", "")
            results.append({"id": case.id, "status": user_val == expected_val})
        except Exception as e:
            results.append({"id": case.id, "status": False, "error": str(e)})

    return results


# ============================= Landing =================================
class LandingTemplateView(TemplateView):
    template_name = 'landing.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('account')
        return super().get(request, *args, **kwargs)


# ============================= Auth ================================
def generate_six_digit_number():
    return random.randint(100000, 999999)

def send_verification_email(receiver_email, first_name, otp_code):
    from decouple import config

    port = 465
    smtp_server = "smtp.gmail.com"
    sender_email = config("GMAIL_SENDER_EMAIL", default=None)
    app_password = config("GMAIL_APP_PASSWORD", default=None)

    if not sender_email or not app_password:
        return False

    subject = "Your Verification Code"
    body = f"Hello {first_name},\n\nYour verification code is: {otp_code}\n\nIt expires in 60 seconds."
    full_message = f"Subject: {subject}\n\n{body}"
    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL(smtp_server, port, context=context) as server:
            server.login(sender_email, app_password)
            server.sendmail(sender_email, receiver_email, full_message)
        return True
    except Exception:
        return False

class RegisterView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('account')
        return render(request, "register.html")

    def post(self, request):
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        # Check duplicate email before sending OTP
        if User.objects.filter(email=email).exists():
            return render(request, "register.html", {"error": "An account with this email already exists."})

        otp_code = generate_six_digit_number()
        data = {
            'first_name': first_name,
            'last_name': last_name,
            'password': password,
            'otp': otp_code,
        }
        rd.setex(email, 60, json.dumps(data))

        email_sent = send_verification_email(email, first_name, otp_code)
        if email_sent:
            return redirect('verify', email=email)
        else:
            return render(request, "register.html", {"error": "Could not send verification email. Please try again."})

def verify_email_view(request, email):
    if request.method == 'POST':
        user_otp = request.POST.get('otp')
        raw_data = rd.get(email)

        if not raw_data:
            return render(request, 'verify_email.html', {'email': email, 'error': 'Code expired. Please register again.'})

        data = json.loads(raw_data)
        if str(data['otp']) == str(user_otp):
            # Guard against race condition / duplicate submission
            if User.objects.filter(email=email).exists():
                return redirect('login')
            user = User.objects.create_user(
                email=email,
                first_name=data['first_name'],
                last_name=data['last_name'],
                password=data['password'],
            )
            rd.delete(email)
            login(request, user)
            return redirect('account')
        else:
            return render(request, 'verify_email.html', {'email': email, 'error': 'Invalid code. Please try again.'})
    return render(request, 'verify_email.html', {'email': email})

class MyLoginView(LoginView):
    template_name = 'login.html'

    def get_success_url(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return '/admin_dashboard/'
        return '/account/'

def logout_view(request):
    logout(request)
    return redirect('landing')


# ============================= Admin =================================
class AdminDashboardView(AdminContextMixin, StaffRequiredMixin, TemplateView):
    template_name = 'admin/admin.html'

class ProblemCreateView(AdminContextMixin, StaffRequiredMixin, CreateView):
    model = Problem
    template_name = 'admin/admin.html'
    fields = ['title', 'category', 'function_name', 'params', 'description', 'stars']
    success_url = reverse_lazy('admin_dashboard')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-problem-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'add-problem-tab'
        messages.success(self.request, 'Problem created successfully!')
        return super().form_valid(form)

class TestCaseCreateView(AdminContextMixin, StaffRequiredMixin, CreateView):
    model = Testcase
    template_name = 'admin/admin.html'
    fields = ['problem', 'argument', 'result']
    success_url = reverse_lazy('admin_dashboard')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-testcase-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'add-testcase-tab'
        messages.success(self.request, 'Test case created successfully!')
        return super().form_valid(form)

class CategoryCreateView(AdminContextMixin, StaffRequiredMixin, CreateView):
    model = Category
    template_name = 'admin/admin.html'
    fields = ['name', 'description']
    success_url = reverse_lazy('admin_dashboard')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-category-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'add-category-tab'
        messages.success(self.request, 'Category created successfully!')
        return super().form_valid(form)

class ProblemUpdateView(AdminContextMixin, StaffRequiredMixin, UpdateView):
    model = Problem
    fields = ['title', 'category', 'description', 'function_name', 'params', 'stars']
    template_name = 'admin/admin.html'
    success_url = reverse_lazy('admin_dashboard')
    pk_url_kwarg = 'id'
    context_object_name = 'problem'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-problem-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'show-problems-tab'
        messages.success(self.request, 'Problem updated successfully!')
        return super().form_valid(form)

class CategoryUpdateView(AdminContextMixin, StaffRequiredMixin, UpdateView):
    model = Category
    fields = ['name', 'description']
    template_name = 'admin/admin.html'
    success_url = reverse_lazy('admin_dashboard')
    pk_url_kwarg = 'id'
    context_object_name = 'category'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-category-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'show-categories-tab'
        messages.success(self.request, 'Category updated successfully!')
        return super().form_valid(form)

class TestcaseUpdateView(AdminContextMixin, StaffRequiredMixin, UpdateView):
    model = Testcase
    fields = ['problem', 'argument', 'result']
    template_name = 'admin/admin.html'
    success_url = reverse_lazy('admin_dashboard')
    pk_url_kwarg = 'id'
    context_object_name = 'testcase'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['last_tab'] = 'add-testcase-tab'
        return context

    def form_valid(self, form):
        self.request.session['last_admin_tab'] = 'show-testcases-tab'
        messages.success(self.request, 'Test case updated successfully!')
        return super().form_valid(form)

class ProblemDeleteView(StaffRequiredMixin, View):
    """Accepts POST only — prevents CSRF/accidental deletion via GET."""
    def post(self, request, id):
        problem = get_object_or_404(Problem, id=id)
        title = problem.title
        problem.delete()
        request.session['last_admin_tab'] = 'show-problems-tab'
        messages.success(request, f'Problem "{title}" deleted successfully!')
        return redirect('admin_dashboard')

class UserDeleteView(StaffRequiredMixin, View):
    """Accepts POST only."""
    def post(self, request, id):
        user = get_object_or_404(User, id=id)
        email = user.email
        user.delete()
        request.session['last_admin_tab'] = 'show-users-tab'
        messages.success(request, f'User "{email}" deleted successfully!')
        return redirect('admin_dashboard')

class CategoryDeleteView(StaffRequiredMixin, View):
    """Accepts POST only."""
    def post(self, request, id):
        category = get_object_or_404(Category, id=id)
        name = category.name
        category.delete()
        request.session['last_admin_tab'] = 'show-categories-tab'
        messages.success(request, f'Category "{name}" deleted successfully!')
        return redirect('admin_dashboard')

class TestcaseDeleteView(StaffRequiredMixin, View):
    """Accepts POST only."""
    def post(self, request, id):
        testcase = get_object_or_404(Testcase, id=id)
        testcase.delete()
        request.session['last_admin_tab'] = 'show-testcases-tab'
        messages.success(request, 'Test case deleted successfully!')
        return redirect('admin_dashboard')


# ============================= User =================================
class AccountCategoryView(LoginRequiredMixin, ListView):
    model = Category
    template_name = 'account/account.html'
    context_object_name = 'categories'

    def get_queryset(self):
        return Category.objects.annotate(
            total_problems=Count('problem', distinct=True),
            solved_problems=Count(
                'problem',
                filter=Q(
                    problem__userproblemstatus__user=self.request.user,
                    problem__userproblemstatus__is_solved=True
                ),
                distinct=True
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        for cat in context['categories']:
            if cat.total_problems > 0:
                cat.progress_percent = int((cat.solved_problems / cat.total_problems) * 100)
            else:
                cat.progress_percent = 0

        context['solved_ids'] = list(UserProblemStatus.objects.filter(
            user=self.request.user,
            is_solved=True
        ).values_list('problem_id', flat=True))
        context['solved_count'] = len(context['solved_ids'])
        return context

class CategoryProblemsView(LoginRequiredMixin, ListView):
    model = Problem
    template_name = 'account/account.html'
    context_object_name = 'problems'

    def get_queryset(self):
        return Problem.objects.filter(category_id=self.kwargs['pk']).select_related('category')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = get_object_or_404(Category, pk=self.kwargs['pk'])
        context['solved_ids'] = list(UserProblemStatus.objects.filter(
            user=self.request.user,
            is_solved=True
        ).values_list('problem_id', flat=True))
        context['solved_count'] = len(context['solved_ids'])
        return context

class ProblemDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        problem = get_object_or_404(Problem, pk=pk)
        testcases = Testcase.objects.filter(problem=problem)
        solution = Solution.objects.filter(user=request.user, problem=problem).first()

        if solution and solution.status:
            default_code = solution.code
        else:
            default_code = f"def {problem.function_name}({problem.params}):\n    "

        return self._render_page(request, problem, testcases, default_code)

    def post(self, request, pk):
        problem = get_object_or_404(Problem, pk=pk)
        testcases = Testcase.objects.filter(problem=problem)
        solution_code = request.POST.get('solution_code', '')

        result = check_test_case(solution_code, testcases)
        all_passed = bool(result) and all(
            res.get('status') is True for res in result if 'error' not in res
        )

        if all_passed:
            UserProblemStatus.objects.update_or_create(
                user=request.user,
                problem=problem,
                defaults={'is_solved': True}
            )
            Solution.objects.update_or_create(
                user=request.user,
                problem=problem,
                defaults={'status': True, 'code': solution_code}
            )
            messages.success(request, f'🎉 Congratulations! You solved "{problem.title}"!')

        return self._render_page(request, problem, testcases, solution_code, result, all_passed)

    def _render_page(self, request, problem, testcases, code, result=None, all_passed=False):
        solved_ids = list(UserProblemStatus.objects.filter(
            user=request.user, is_solved=True
        ).values_list('problem_id', flat=True))

        return render(request, 'account/account.html', {
            "problem": problem,
            "testcases": testcases,
            "result": result,
            "solution_code": code,
            "all_passed": all_passed,
            "solved_ids": solved_ids,
            "solved_count": len(solved_ids),
        })

class ProfileUpdateView(LoginRequiredMixin, View):
    def post(self, request):
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        user = request.user
        user.first_name = first_name
        user.last_name = last_name
        user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('account')