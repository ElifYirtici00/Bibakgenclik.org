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

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "motivasyon" in form.base_fields:
            form.base_fields["motivasyon"].label = "Neden gönüllü olmak istiyorsunuz?"
        return form

    def save_model(self, request, obj, form, change):
        if change: # Eğer mevcut bir kayıt güncelleniyorsa
            try:
                # Veritabanındaki eski halini alıyoruz
                old_obj = Gonullu.objects.get(pk=obj.pk)
                # Eğer daha önce onaylı değildi ama şimdi onaylandıysa (kutuya tıklandıysa)
                if not old_obj.edevlet_onayli and obj.edevlet_onayli:
                    self.send_approval_email(obj)
            except Gonullu.DoesNotExist:
                pass
        
        super().save_model(request, obj, form, change)

    def send_approval_email(self, obj):
        subject = "bi'BAK Gönüllülük Başvurunuz Onaylandı!"
        # İstediğin mail metni
        message = f"""Merhaba,

Sakarya Üniversitesi Gençlik ve Gönüllülük Ekibi olarak web sitemiz üzerinden gerçekleştirdiğiniz gönüllü başvurunuz incelenmiş ve başarıyla onaylanmıştır. 

Artık sistemimize giriş yaparak yaşlı bireylere yönelik yardım taleplerini görüntüleyebilir ve destek olabilirsiniz.

Toplumda dayanışmayı güçlendirmeye katkı sağladığınız için teşekkür ederiz. Sizin gibi gönüllüler sayesinde daha fazla insana ulaşabiliyoruz.

Herhangi bir sorunuz olması durumunda bizimle iletişime geçmekten çekinmeyiniz.

Sevgi ve saygılarımızla,
Sakarya Üniversitesi
Gençlik ve Gönüllülük Ekibi"""
        
        from_email = settings.EMAIL_HOST_USER # bibakg5454@gmail.com
        recipient_list = [obj.user.email]
        
        try:
            send_mail(subject, message, from_email, recipient_list, fail_silently=False)
            print(f"BAŞARI: {obj.user.email} adresine onay maili gönderildi.")
        except Exception as e:
            print(f"HATA: Mail gönderilemedi! Detay: {e}")

# Inline ve Diğer Ayarlar
class ZiyaretFotoInline(admin.TabularInline):
    model = ZiyaretFoto
    extra = 3
    readonly_fields = ['image_preview']
    fields = ['image', 'image_preview']

    def image_preview(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return mark_safe(f'<img src="{obj.image.url}" width="150" />')
        return "Henüz resim yüklenmedi"

class YardimAdmin(admin.ModelAdmin):
    list_display = ('gonullu', 'yasli', 'yardim_tarihi')
    inlines = [ZiyaretFotoInline]

# Kayıtları yenile
if admin.site.is_registered(Yardim): admin.site.unregister(Yardim)
if admin.site.is_registered(Gonullu): admin.site.unregister(Gonullu)
if admin.site.is_registered(Yasli): admin.site.unregister(Yasli)

admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)
