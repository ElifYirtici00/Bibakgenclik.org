# -*- coding: utf-8 -*-
from django.db import models
from django.utils import timezone
from ..validators import validate_tckn  # Arkadaşının eklediği merkezi kontrol

class Yasli(models.Model):
    ad_soyad = models.CharField(max_length=100)
    adres = models.TextField()
    
    # TC No artık merkezi validator ile korunuyor
    tc_no = models.CharField(
        max_length=11, 
        unique=True, 
        validators=[validate_tckn],
        blank=True,
        null=True
    )
    
    # Telefon formatı (+90 ile başlar)
    telefon = models.CharField(max_length=15) 

    ihtiyac = models.TextField(verbose_name="Yaşlının İhtiyacı")
    enlem = models.FloatField()
    boylam = models.FloatField()
    son_ziyaret_tarihi = models.DateField(null=True, blank=True)
    
    # Varsayılan durum
    durum = models.CharField(max_length=50, default="Ziyaret Bekleniyor")

    class Meta:
        verbose_name = "Yaşlı"
        verbose_name_plural = "Yaşlılar"

    def __str__(self):
        return self.ad_soyad

    # --- Arkadaşının İstediği Yeni "Zeki" Özellikler ---

    @property
    def color(self):
        """Haritadaki marker (nokta) rengi"""
        if not self.son_ziyaret_tarihi:
            return "red"
        
        fark = (timezone.localdate() - self.son_ziyaret_tarihi).days
        if fark <= 3:
            return "green"
        elif fark <= 10:
            return "orange"
        else:
            return "red"

    @property
    def renk(self):
        """Sidebar'daki kartın CSS sınıfı (arkadaşının istediği isimle)"""
        color_map = {
            "red": "status-red",
            "green": "status-green",
            "orange": "status-orange"
        }
        return color_map.get(self.color, "status-red")

    @property
    def badge(self):
        """Bootstrap veya CSS badge sınıfı"""
        if self.color == "green":
            return "badge-success"
        elif self.color == "orange":
            return "badge-warning"
        return "badge-danger"

    @property
    def message(self):
        """Ekranda görünecek durum metni"""
        if self.color == "green":
            return "Ziyaret Edildi"
        elif self.color == "orange":
            return "Ziyaret Yaklaşıyor"
        return "Ziyaret Bekleniyor"
