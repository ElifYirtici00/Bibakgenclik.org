# -*- coding: utf-8 -*-
from django.contrib import admin
from django.utils.safestring import mark_safe
from django.core.mail import send_mail
from django.conf import settings
from .models.Gonullu import Gonullu
from .models.Yasli import Yasli
from .models.Yardim import Yardim
from .models.ZiyaretFoto import ZiyaretFoto

class GonulluAdmin(admin.ModelAdmin):
    list_display = ('user', 'tc_no', 'telefon', 'edevlet_onayli')
    list_filter = ('edevlet_onayli',)
    search_fields = ('user__username', 'tc_no')
    fields = ('user', 'tc_no', 'telefon', 'motivasyon', 'edevlet_onayli')

    # Motivasyon alanının adını admin panelinde senin istediğin soruyla değiştiriyoruz
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "motivasyon" in form.base_fields:
            form.base_fields["motivasyon"].label = "Neden gönüllü olmak istiyorsunuz?"
        return form

    def save_model(self, request, obj, form, change):
        # Eğer bir kayıt güncelleniyorsa (change=True)
        if change:
            try:
                # Veritabanındaki güncellenmeden önceki halini alıyoruz
                old_obj = Gonullu.objects.get(pk=obj.pk)
                # Eğer onay durumu False'tan True'ya çekildiyse mail gönder
                if not old_obj.edevlet_onayli and obj.edevlet_onayli:
                    self.send_approval_email(obj)
            except Gonullu.DoesNotExist:
                pass
        
        super().save_model(request, obj, form, change)

    def send_approval_email(self, obj):
        subject = "bi'BAK Gönüllülük Başvurunuz Onaylandı!"
        message = f"""
Merhaba {obj.user.username},

bi'BAK Sakarya Gönüllülük Platformu için yapmış olduğunuz başvuru incelenmiş ve onaylanmıştır.
Artık sisteme giriş yapabilir ve yardım faaliyetlerine katılabilirsiniz.

Gönüllü olduğunuz için teşekkür ederiz!
        """
        from_email = "bibakg5454@gmail.com"
        recipient_list = [obj.user.email]
        
        try:
            send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        except Exception as e:
            # Hata oluşursa konsola yazdır (Loglama)
            print(f"Mail gönderme hatası: {e}")

# 1. Fotoğrafları Yardım sayfasının içine gömmek için Inline yapısı
class ZiyaretFotoInline(admin.TabularInline):
    model = ZiyaretFoto
    extra = 3
    readonly_fields = ['image_preview']
    fields = ['image', 'image_preview']

    def image_preview(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return mark_safe(f'<img src="{obj.image.url}" width="150" />')
        return "Henüz resim yüklenmedi"

# 2. Yardım Admin Paneli Özelleştirmesi
class YardimAdmin(admin.ModelAdmin):
    list_display = ('gonullu', 'yasli', 'yardim_tarihi')
    inlines = [ZiyaretFotoInline]

# 3. Modelleri Kaydet
# Hata almamak için önce kayıtları temizleyip sonra yeni halleriyle ekliyoruz
if admin.site.is_registered(Yardim): admin.site.unregister(Yardim)
if admin.site.is_registered(Gonullu): admin.site.unregister(Gonullu)
if admin.site.is_registered(Yasli): admin.site.unregister(Yasli)

admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)
