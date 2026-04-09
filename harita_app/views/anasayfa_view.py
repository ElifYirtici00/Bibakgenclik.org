# -*- coding: utf-8 -*-
from django.shortcuts import render

def anasayfa_view(request):
    # Statistics for the landing page
    context = {
        'total_aid': 150,
        'active_volunteers': 45,
    }
    return render(request, "harita_app/anasayfa.html", context)