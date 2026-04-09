# -*- coding: utf-8 -*-
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from ..validators import validate_tckn  # Arkadaşının eklediği merkezi kontrol

class Gonullu(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    
    # TC No: Hem uzunluk hem de algoritma kontrolü (validate_tckn) tek alanda birleşti
    tc_no = models.CharField(
        max_length=11, 
        unique=True, 
        validators=[validate_tckn]
    )
    
    # Telefon: +90 formatı zorunluluğu
    telefon = models.CharField(
        max_length=13,
        validators=[
            RegexValidator(
                regex=r"^\+90\d{10}$",
                message="Telefon numarası +90 ile başlamalı ve devamında 10 rakam olmalıdır."
            )
        ],
    )
    
    # Yönetici Onayı (Kayıt olanlar bekleme sayfasına düşer)
    edevlet_onayli = models.BooleanField(default=False, verbose_name="Yönetici Onayı")
    
    # Gönüllünün başvuru sırasında yazdığı yazı
    motivasyon = models.TextField(blank=True, null=True, verbose_name="Gönüllülük Motivasyonu")

    class Meta:
        verbose_name = "Gönüllü"
        verbose_name_plural = "Gönüllüler"

    def __str__(self):
        durum = "Onaylı" if self.edevlet_onayli else "Onay Bekliyor"
        return f"{self.user.get_full_name() or self.user.username} - ({durum})"