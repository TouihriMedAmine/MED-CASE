from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = 'student', 'Étudiant'
        TRAINER = 'trainer', 'Formateur'
        ADMIN = 'admin', 'Admin'

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.STUDENT)
    year_label = models.CharField(max_length=64, blank=True)
    specialty = models.CharField(max_length=80, blank=True)
    institution = models.CharField(max_length=120, blank=True, default='Faculté de médecine')

    def display_name(self):
        full = f'{self.first_name} {self.last_name}'.strip()
        return full or self.username

    def initials(self):
        parts = self.display_name().split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return (self.display_name()[:2] or 'MC').upper()
