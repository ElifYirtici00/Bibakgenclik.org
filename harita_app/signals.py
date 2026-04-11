# -*- coding: utf-8 -*-
from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models.Gonullu import Gonullu


@receiver(pre_save, sender=Gonullu)
def gonullu_onceki_onay_durumunu_sakla(sender, instance, **kwargs):
    if not instance.pk:
        instance._onceki_onay_durumu = False
        return

    try:
        onceki_kayit = Gonullu.objects.get(pk=instance.pk)
        instance._onceki_onay_durumu = onceki_kayit.edevlet_onayli
    except Gonullu.DoesNotExist:
        instance._onceki_onay_durumu = False


@receiver(post_save, sender=Gonullu)
def onay_maili_gonder(sender, instance, created, **kwargs):
    # Mail sadece onay durumu False'tan True'ya gectiginde gonderilir.
    onceki_onay_durumu = getattr(instance, "_onceki_onay_durumu", False)
    if created or onceki_onay_durumu or not instance.edevlet_onayli:
        return

    user_email = instance.user.email
    if not user_email:
        print("--- HATA: Kullanici e-postasi bulunamadi! ---")
        return

    subject = "Sakarya Yardım Projesi - Başvurunuz Onaylandı"
    message = (
        "Merhaba,\n\n"
        "Sakarya Üniversitesi Gençlik ve Gönüllülük Ekibi olarak web sitemiz üzerinden "
        "gerçekleştirdiğiniz gönüllü başvurunuz incelenmiş ve başarıyla onaylanmıştır. 🎉\n\n"
        "Artık sistemimize giriş yaparak yaşlı bireylere yönelik yardım taleplerini "
        "görüntüleyebilir ve destek olabilirsiniz.\n\n"
        "Toplumda dayanışmayı güçlendirmeye katkı sağladığınız için teşekkür ederiz. "
        "Sizin gibi gönüllüler sayesinde daha fazla insana ulaşabiliyoruz.\n\n"
        "Herhangi bir sorunuz olması durumunda bizimle iletişime geçmekten çekinmeyiniz.\n\n"
        "Sevgi ve saygılarımızla,\n"
        "Sakarya Üniversitesi\n"
        "Gençlik ve Gönüllülük Ekibi"
    )

    try:
        send_mail(subject, message, settings.EMAIL_HOST_USER, [user_email], fail_silently=False)
        print(f"--- MAIL GONDERILDI: {user_email} ---")
    except Exception as e:
        print(f"--- MAIL HATASI: {str(e)} ---")
