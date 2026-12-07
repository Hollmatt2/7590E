from django.db import migrations
from django.db.models.functions import Lower


def link(apps, schema_editor):
    """Give every vendor name already on an agreement a Vendor row, and point the agreement at it."""
    Vendor, Agreement = apps.get_model("core", "Vendor"), apps.get_model("core", "Agreement")
    for agreement in Agreement.objects.filter(vendor_ref__isnull=True):
        vendor = Vendor.objects.filter(name__iexact=agreement.vendor).first() or Vendor.objects.create(name=agreement.vendor)
        agreement.vendor_ref = vendor
        agreement.save(update_fields=["vendor_ref"])


class Migration(migrations.Migration):
    dependencies = [("core", "0013_vendor")]
    operations = [migrations.RunPython(link, migrations.RunPython.noop)]
