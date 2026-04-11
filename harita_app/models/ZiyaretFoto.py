from django.contrib.auth.models import User
from django.db import models
from .Yardim import Yardim
class ZiyaretFoto(models.Model):
    yardim = models.ForeignKey(Yardim, on_delete=models.CASCADE, related_name='fotograflar')
    image = models.ImageField(upload_to="ziyaret_fotolari/")