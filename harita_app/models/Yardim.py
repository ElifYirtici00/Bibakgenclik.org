from django.db import models, router, transaction
from django.db.models import Q
from django.utils import timezone

from .Yasli import Yasli


class Yardim(models.Model):
    DURUM_CHOICES = [
        ("istek_atildi", "Ziyaret İsteği Gönderildi"),
        ("tamamlandi", "Ziyaret Tamamlandı"),
    ]

    gonullu = models.ForeignKey("Gonullu", on_delete=models.CASCADE, related_name="yardimlar")
    yasli = models.ForeignKey("Yasli", on_delete=models.CASCADE, related_name="yardimlar")

    yardim_tarihi = models.DateTimeField(auto_now_add=True)
    aciklama = models.TextField(blank=True, null=True)
    durum = models.CharField(max_length=20, choices=DURUM_CHOICES, default="istek_atildi")
    hisler = models.TextField(blank=True, null=True)
    fotograf = models.ImageField(upload_to="ziyaretler/", blank=True, null=True)

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        using = using or router.db_for_write(type(self), instance=self)
        if update_fields is not None:
            update_fields = frozenset(update_fields)
        with transaction.atomic(using=using):
            super().save(
                force_insert=force_insert, force_update=force_update, using=using, update_fields=update_fields,
            )
            if update_fields is not None:
                if {"durum", "yardim_tarihi", "yasli", "yasli_id"}.isdisjoint(update_fields):
                    return
                self.refresh_from_db(using=using, fields=["durum", "yardim_tarihi", "yasli"])
            if self.durum == "tamamlandi":
                visit_date = timezone.localdate(self.yardim_tarihi)
                Yasli.objects.using(using).filter(pk=self.yasli_id).filter(
                    Q(son_ziyaret_tarihi__lte=visit_date) | Q(son_ziyaret_tarihi__isnull=True),
                ).update(son_ziyaret_tarihi=visit_date, durum="Ziyaret Edildi")

    def __str__(self):
        return f"{self.gonullu} -> {self.yasli} ({self.get_durum_display()})"
