from django.contrib.auth.models import User
from django.db import models

class Yardim(models.Model):
    # Senin mevcut DURUM seçeneklerin
    DURUM_CHOICES = [
        ('istek_atildi', 'Ziyaret İsteği Gönderildi'),
        ('tamamlandi', 'Ziyaret Tamamlandı'),
    ]

    gonullu = models.ForeignKey(
        "Gonullu", on_delete=models.CASCADE, related_name="yardimlar"
    )
    yasli = models.ForeignKey(
        "Yasli", on_delete=models.CASCADE, related_name="yardimlar"
    )

    yardim_tarihi = models.DateTimeField(auto_now_add=True)
    aciklama = models.TextField(blank=True, null=True) # Bu alanı boş bırakılabilir yaptık
    
    # --- YENİ ALANLAR ---
    durum = models.CharField(max_length=20, choices=DURUM_CHOICES, default='istek_atildi')
    hisler = models.TextField(blank=True, null=True) # Ziyaret sonundaki duygu ve düşünceler
    fotograf = models.ImageField(upload_to='ziyaretler/', blank=True, null=True)
    # --------------------

    def save(self, *args, **kwargs):
        # Sadece ziyaret tamamlandığında yaşlının son ziyaret tarihini güncelle
        if self.durum == 'tamamlandi':
            self.yasli.son_ziyaret_tarihi = self.yardim_tarihi.date()
            self.yasli.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.gonullu} -> {self.yasli} ({self.get_durum_display()})"
