from django.contrib import admin

from .models import Attempt, Badge, ClinicalCase, Message, Notification, Resource


admin.site.register(ClinicalCase)
admin.site.register(Attempt)
admin.site.register(Badge)
admin.site.register(Resource)
admin.site.register(Message)
admin.site.register(Notification)
