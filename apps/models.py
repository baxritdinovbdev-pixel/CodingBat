from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractUser, UserManager
from django.db.models import (
    CharField, Model, EmailField, ForeignKey, CASCADE,
    TextField, BooleanField, DateTimeField
)


class CustomUserManager(UserManager):
    def _create_user_object(self, email, password, **extra_fields):
        if not email:
            raise ValueError("The given email must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.password = make_password(password)
        return user

    def _create_user(self, email, password, **extra_fields):
        user = self._create_user_object(email, password, **extra_fields)
        user.save(using=self._db)
        return user

    def create_user(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)

class User(AbstractUser):
    email = EmailField("email address", blank=True, unique=True)
    objects = CustomUserManager()
    username = None
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    class Meta:
        ordering = ['-date_joined']

class Category(Model):
    name = CharField(max_length=255)
    description = TextField()

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

class Problem(Model):
    title = CharField(max_length=255)
    description = TextField()
    stars = BooleanField(default=False)
    function_name = CharField(max_length=50)
    params = CharField(max_length=255)
    category = ForeignKey(Category, on_delete=CASCADE)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

class Testcase(Model):
    problem = ForeignKey(Problem, on_delete=CASCADE)
    argument = TextField()
    result = TextField()

    class Meta:
        ordering = ['problem', 'id']

    def __str__(self):
        return f"Testcase for {self.problem.title}"

class Solution(Model):
    code = TextField()
    status = BooleanField(default=False)
    user = ForeignKey(User, on_delete=CASCADE)
    problem = ForeignKey(Problem, on_delete=CASCADE)

    class Meta:
        ordering = ['-id']
        unique_together = ('user', 'problem')

    def __str__(self):
        state = 'solved' if self.status else 'attempted'
        return f"{self.user.email} — {self.problem.title} ({state})"

class UserProblemStatus(Model):
    user = ForeignKey(User, on_delete=CASCADE)
    problem = ForeignKey(Problem, on_delete=CASCADE)
    is_solved = BooleanField(default=False)
    solved_at = DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'problem')
        ordering = ['-solved_at']

    def __str__(self):
        return f"{self.user.email} - {self.problem.title}"