from django import forms
from django.contrib import admin
from django.core.files.uploadedfile import UploadedFile
from django.utils.html import format_html

from .forms import temiz_ziyaret_fotografi
from .models.Gonullu import Gonullu
from .models.Yardim import Yardim
from .models.Yasli import Yasli
from .models.ZiyaretFoto import ZiyaretFoto


@admin.register(Gonullu)
class GonulluAdmin(admin.ModelAdmin):
    list_display = ("user", "edevlet_onayli")
    list_filter = ("edevlet_onayli",)
    search_fields = ("user__username", "tc_no")
    fields = ("user", "tc_no", "telefon", "motivasyon", "edevlet_onayli")


class ZiyaretFotoAdminForm(forms.ModelForm):
    def clean_image(self):
        image = self.cleaned_data["image"]
        return temiz_ziyaret_fotografi(image) if isinstance(image, UploadedFile) else image


class ZiyaretFotoInline(admin.TabularInline):
    model = ZiyaretFoto
    form = ZiyaretFotoAdminForm
    extra = 3
    readonly_fields = ["image_preview"]
    fields = ["image", "image_preview"]

    def image_preview(self, obj):
        if obj and obj.image:
            return format_html('<img src="{}" width="150" alt="Ziyaret fotoğrafı">', obj.image.url)
        return "Resim yüklenmedi"


class YardimAdminForm(forms.ModelForm):
    def clean_fotograf(self):
        fotograf = self.cleaned_data["fotograf"]
        return temiz_ziyaret_fotografi(fotograf) if isinstance(fotograf, UploadedFile) else fotograf


@admin.register(Yardim)
class YardimAdmin(admin.ModelAdmin):
    form = YardimAdminForm
    list_display = ("gonullu", "yasli", "yardim_tarihi")
    inlines = [ZiyaretFotoInline]


admin.site.register(Yasli)
