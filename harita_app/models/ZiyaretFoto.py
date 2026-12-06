from django.db import models


class ZiyaretFoto(models.Model):
    yardim = models.ForeignKey("Yardim", on_delete=models.CASCADE, related_name="fotograflar")
    image = models.ImageField(upload_to="ziyaret_fotolari/")
