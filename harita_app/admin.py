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
        if change:
            try:
                old_obj = Gonullu.objects.get(pk=obj.pk)
                # Eğer kutucuk işaretlendiyse mail fonksiyonunu çağır
                if not old_obj.edevlet_onayli and obj.edevlet_onayli:
                    print(f"DEBUG: {obj.user.username} için onay verildi, mail gönderiliyor...")
                    self.send_approval_email(obj)
            except Gonullu.DoesNotExist:
                pass
        
        super().save_model(request, obj, form, change)

    def send_approval_email(self, obj):
        subject = "bi'BAK Gönüllülük Başvurunuz Onaylandı!"
        message = f"Merhaba {obj.user.username},\n\nbi'BAK Sakarya başvurunuz onaylanmıştır!"
        
        # settings içindeki kullanıcı adını kullanmak daha sağlıklıdır
        from_email = settings.EMAIL_HOST_USER 
        recipient_list = [obj.user.email]
        
        try:
            # auth_user ve auth_password'ü açıkça belirtmek bazen sorunu çözer
            send_mail(
                subject, 
                message, 
                from_email, 
                recipient_list, 
                fail_silently=False,
                auth_user=settings.EMAIL_HOST_USER,
                auth_password=settings.EMAIL_HOST_PASSWORD
            )
            print("DEBUG: Mail başarıyla gönderildi!")
        except Exception as e:
            print(f"--- KRİTİK MAİL HATASI ---")
            print(f"Hata Detayı: {e}")
            print(f"-------------------------")

# Fotoğraf ve Diğer Admin Ayarları (Değişmedi)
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

if admin.site.is_registered(Yardim): admin.site.unregister(Yardim)
if admin.site.is_registered(Gonullu): admin.site.unregister(Gonullu)
if admin.site.is_registered(Yasli): admin.site.unregister(Yasli)

admin.site.register(Yardim, YardimAdmin)
admin.site.register(Gonullu, GonulluAdmin)
admin.site.register(Yasli)
