from django.contrib.auth.models import User
from django.db import models


class Yardim(models.Model):
    gonullu = models.ForeignKey(
        "Gonullu", on_delete=models.CASCADE, related_name="yardimlar"
    )
    yasli = models.ForeignKey(
        "Yasli", on_delete=models.CASCADE, related_name="yardimlar"
    )

    yardim_tarihi = models.DateTimeField(auto_now_add=True)
    aciklama = models.TextField()

    def save(self, *args, **kwargs):
        self.yasli.son_ziyaret_tarihi = self.yardim_tarihi.date()
        self.yasli.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.gonullu} -> {self.yasli} ({self.yardim_tarihi})"
