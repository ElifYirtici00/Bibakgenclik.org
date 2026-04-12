# -*- coding: utf-8 -*-
from django.contrib import admin
from django.utils.safestring import mark_safe
from django.core.mail import send_mail, get_connection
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
        if change:
            try:
                # Nesnenin veritabanındaki eski halini (cache'siz) kontrol et
                old_obj = Gonullu.objects.get(pk=obj.pk)
                # Sadece onay durumu False'tan True'ya geçtiğinde çalışır
                if not old_obj.edevlet_onayli and obj.edevlet_onayli:
                    print(f"DEBUG: {obj.user.email} adresi için mail süreci başlatıldı.")
                    self.send_approval_email(obj)
            except Gonullu.DoesNotExist:
                pass
        
        super().save_model(request, obj, form, change)

    def send_approval_email(self, obj):
        subject = "bi'BAK Gönüllülük Başvurunuz Onaylandı!"
        
        # İstediğin mail metni (Birebir)
        message = f"""Merhaba,

Sakarya Üniversitesi Gençlik ve Gönüllülük Ekibi olarak web sitemiz üzerinden gerçekleştirdiğiniz gönüllü başvurunuz incelenmiş ve başarıyla onaylanmıştır. 

Artık sistemimize giriş yaparak yaşlı bireylere yönelik yardım taleplerini görüntüleyebilir ve destek olabilirsiniz.

Toplumda dayanışmayı güçlendirmeye katkı sağladığınız için teşekkür ederiz. Sizin gibi gönüllüler sayesinde daha fazla insana ulaşabiliyoruz.

Herhangi bir sorunuz olması durumunda bizimle iletişime geçmekten çekinmeyiniz.

Sevgi ve saygılarimizla,
Sakarya Üniversitesi
Gençlik ve Gönüllülük Ekibi"""

        try:
            # Bağlantıyı manuel oluşturmak Gmail'deki takılmaları önleyebilir
            connection = get_connection() 
            
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,  # bibakg5454@gmail.com
                [obj.user.email],
                fail_silently=False,
                connection=connection
            )
            print(f"LOG: Mail {obj.user.email} adresine başarıyla iletildi.")
        except Exception as e:
            # Hata varsa terminalde (siyah ekranda) detaylıca görünecek
            print(f"--- KRİTİK MAİL HATASI ---")
            print(f"Hata: {e}")
            print(f"-------------------------")

# Fotoğraf Inline Ayarları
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

# Admin kayıtlarını temizle ve yeniden kaydet
if admin.site.is_registered(Yardim): admin.site.unregister(Yardim)
if admin.site.is_registered(Gonullu): admin.site.unregister(Gonullu)
if admin.site.is_registered(Yasli): admin.site.unregister(Yasli)

admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)
