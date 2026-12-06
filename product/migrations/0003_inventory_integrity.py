from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('product', '0002_rename_category_id_product_category')]
    operations = [
        migrations.AlterField(model_name='product', name='image_url', field=models.URLField(blank=True)),
        migrations.AlterField(model_name='product', name='category', field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='products', to='product.category')),
        migrations.AlterField(model_name='order', name='product', field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='product.product')),
        migrations.AlterField(model_name='order', name='user', field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
        migrations.AddConstraint(model_name='product', constraint=models.CheckConstraint(condition=models.Q(price__gte=0), name='product_price_nonnegative')),
        migrations.AddConstraint(model_name='order', constraint=models.CheckConstraint(condition=models.Q(quantity__gt=0), name='order_quantity_positive')),
    ]
