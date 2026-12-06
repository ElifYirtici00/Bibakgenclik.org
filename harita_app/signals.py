# -*- coding: utf-8 -*-
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models.Gonullu import Gonullu
from .notifications import send_notification


@receiver(pre_save, sender=Gonullu)
def gonullu_onceki_onay_durumunu_sakla(sender, instance, raw, using, update_fields, **kwargs):
    if raw or (update_fields is not None and "edevlet_onayli" not in update_fields):
        return
    if not instance.pk:
        instance._onceki_onay_durumu = False
        return

    try:
        kayitlar = Gonullu.objects.using(using)
        if transaction.get_connection(using).in_atomic_block:
            kayitlar = kayitlar.select_for_update()
        instance._onceki_onay_durumu = kayitlar.values_list("edevlet_onayli", flat=True).get(pk=instance.pk)
    except Gonullu.DoesNotExist:
        instance._onceki_onay_durumu = False


@receiver(post_save, sender=Gonullu)
def onay_maili_gonder(sender, instance, created, raw, using, update_fields, **kwargs):
    if raw or (update_fields is not None and "edevlet_onayli" not in update_fields):
        return
    # Mail sadece onay durumu False'tan True'ya gectiginde gonderilir.
    onceki_onay_durumu = getattr(instance, "_onceki_onay_durumu", False)
    if created or onceki_onay_durumu or not instance.edevlet_onayli:
        return

    user_email = instance.user.email
    if not user_email:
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

    transaction.on_commit(lambda: send_notification(subject, message, [user_email]), using=using)
