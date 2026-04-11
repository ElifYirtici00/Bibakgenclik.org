# -*- coding: utf-8 -*-
from django.contrib import admin
from django.utils.safestring import mark_safe
from .models.Gonullu import Gonullu
from .models.Yasli import Yasli
from .models.Yardim import Yardim
from .models.ZiyaretFoto import ZiyaretFoto

class GonulluAdmin(admin.ModelAdmin):
    list_display = ('user', 'tc_no', 'telefon', 'edevlet_onayli')
    list_filter = ('edevlet_onayli',)
    search_fields = ('user__username', 'tc_no')
    # Motivasyon alanini burada gorebilirsin
    fields = ('user', 'tc_no', 'telefon', 'motivasyon', 'edevlet_onayli')

# 1. Fotoğrafları Yardım sayfasının içine gömmek için Inline yapısı
class ZiyaretFotoInline(admin.TabularInline):
    model = ZiyaretFoto
    extra = 3  # Aynı anda 3 yeni fotoğraf yükleme alanı açar
    readonly_fields = ['image_preview']
    fields = ['image', 'image_preview']

    def image_preview(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return mark_safe(f'<img src="{obj.image.url}" width="150" />')
        return "Henüz resim yüklenmedi"
# 2. Yardım Admin Paneli Özelleştirmesi

class YardimAdmin(admin.ModelAdmin):
    list_display = ('gonullu', 'yasli', 'yardim_tarihi') # Tarihi de eklemek takibi kolaylaştırır
    inlines = [ZiyaretFotoInline]


# 3. Modelleri Kaydet
# ÖNEMLİ: Eğer Yardim daha önce tek başına kaydedildiyse hata almamak için 
# önce unregister yapabilirsin veya direkt bu yeni haliyle kaydet:
admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)

