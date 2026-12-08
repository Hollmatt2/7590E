"""The web addresses of the Calder app, and the view in core/views.py that handles each one."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("queue/", views.work_queue, name="work_queue"),
    path("decided/", views.decided, name="decided"),
    path("reports/", views.reports, name="reports"),
    path("digest/", views.digest, name="digest"),
    path("agreements/<int:pk>/summary/", views.agreement_summary, name="agreement_summary"),
    path("data/", views.ask_the_data, name="ask_the_data"),
    path("renewals/", views.renewals, name="renewals"),
    path("renewals/calendar/new/", views.renewal_calendar_link, name="renewal_calendar_link"),
    path("renewals/calendar/<str:token>.ics", views.renewal_calendar, name="renewal_calendar"),
    path("vendors/", views.vendors, name="vendors"),
    path("vendors/<int:pk>/", views.vendor_history, name="vendor_history"),
    path("reliability/", views.reliability, name="reliability"),
    path("agreements/new/", views.submit_agreement, name="submit_agreement"),
    path("agreements/mine/", views.my_submissions, name="my_submissions"),
    path("agreements/<int:pk>/", views.agreement_detail, name="agreement_detail"),
    path("agreements/<int:pk>/compare/", views.compare_versions, name="compare_versions"),
    path("agreements/<int:pk>/document/", views.agreement_document, name="agreement_document"),
    path("agreements/<int:pk>/identify/", views.identify, name="identify"),
    path("agreements/<int:pk>/identify/finish/", views.finish_identification, name="finish_identification"),
    path("agreements/<int:pk>/findings/<int:flag_pk>/remove/", views.remove_finding, name="remove_finding"),
    path("agreements/<int:pk>/findings/<int:flag_pk>/decide/", views.decide_flag, name="decide_flag"),
    path("agreements/<int:pk>/review/", views.review, name="review"),
    path("agreements/<int:pk>/review/outcome/", views.dispose, name="dispose"),
    path("agreements/<int:pk>/review/add/", views.add_missed_finding, name="add_missed_finding"),
    path("agreements/<int:pk>/review/note/", views.add_note, name="add_note"),
]
