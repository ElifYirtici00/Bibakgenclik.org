# -*- coding: utf-8 -*-
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models.Gonullu import Gonullu

@receiver(post_save, sender=Gonullu)
def onay_maili_gonder(sender, instance, created, **kwargs):
    # Eger nesne yeni yaratilmadiysa (guncellendiyse) ve onaylandiysa
    if not created and instance.edevlet_onayli:
        
        user_email = instance.user.email
        if user_email:
            subject = 'Sakarya Yardim Projesi - Hesabiniz Onaylandi!'
            message = f'Merhaba {instance.user.username},\n\nBasvurunuz incelendi ve hesabiniz onaylandi. Artik sisteme giris yaparak gonullu faaliyetlerine katilabilirsiniz.'
            
            from_email = settings.EMAIL_HOST_USER 
            recipient_list = [user_email]
            
            try:
                send_mail(subject, message, from_email, recipient_list, fail_silently=False)
                print(f"--- MAIL GONDERILDI: {user_email} ---")
            except Exception as e:
                print(f"--- MAIL HATASI: {str(e)} ---")
        else:
            print("--- HATA: Kullanici e-postasi bulunamadi! ---")