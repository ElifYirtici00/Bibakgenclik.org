# -*- coding: utf-8 -*-
from django.contrib import admin, messages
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

    def save_model(self, request, obj, form, change):
        # 1. Önce veritabanındaki eski hali al (Hangi durumda olduğunu anlamak için)
        send_email = False
        if change:
            old_obj = Gonullu.objects.get(pk=obj.pk)
            # Eğer eskiden onaylı değildi ama şimdi tıklandıysa
            if not old_obj.edevlet_onayli and obj.edevlet_onayli:
                send_email = True
        
        # 2. Kaydı yap
        super().save_model(request, obj, form, change)

        # 3. Eğer onay verildiyse mail gönder
        if send_email:
            self.execute_mail_process(request, obj)

    def execute_mail_process(self, request, obj):
        subject = "bi'BAK Gönüllülük Başvurunuz Onaylandı!"
        message = """Merhaba,

Sakarya Üniversitesi Gençlik ve Gönüllülük Ekibi olarak web sitemiz üzerinden gerçekleştirdiğiniz gönüllü başvurunuz incelenmiş ve başarıyla onaylanmıştır. 

Artık sistemimize giriş yaparak yaşlı bireylere yönelik yardım taleplerini görüntüleyebilir ve destek olabilirsiniz.

Toplumda dayanışmayı güçlendirmeye katkı sağladığınız için teşekkür ederiz. Sizin gibi gönüllüler sayesinde daha fazla insana ulaşabiliyoruz.

Herhangi bir sorunuz olması durumunda bizimle iletişime geçmekten çekinmeyiniz.

Sevgi ve saygılarımızla,
Sakarya Üniversitesi
Gençlik ve Gönüllülük Ekibi"""
        
        try:
            # Doğrudan settings bilgilerini kullanarak gönder
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                [obj.user.email],
                fail_silently=False,
            )
            messages.success(request, f"Onay maili {obj.user.email} adresine başarıyla gönderildi!")
        except Exception as e:
            # Hata oluşursa admin paneline KIRMIZI uyarı fırlat
            messages.error(request, f"Mail Hatası: {str(e)}")

# Fotoğraf ve Diğer Ayarlar
class ZiyaretFotoInline(admin.TabularInline):
    model = ZiyaretFoto
    extra = 3
    readonly_fields = ['image_preview']
    fields = ['image', 'image_preview']
    def image_preview(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return mark_safe(f'<img src="{obj.image.url}" width="150" />')
        return "Resim yüklenmedi"

class YardimAdmin(admin.ModelAdmin):
    list_display = ('gonullu', 'yasli', 'yardim_tarihi')
    inlines = [ZiyaretFotoInline]

# Temiz Kayıt
if admin.site.is_registered(Yardim): admin.site.unregister(Yardim)
if admin.site.is_registered(Gonullu): admin.site.unregister(Gonullu)
if admin.site.is_registered(Yasli): admin.site.unregister(Yasli)

admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)
