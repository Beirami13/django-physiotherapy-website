import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Branch', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=120, verbose_name='نام شعبه')), ('slug', models.SlugField(unique=True, verbose_name='شناسه نشانی')),
            ('address', models.TextField(blank=True, verbose_name='آدرس')), ('phone', models.CharField(blank=True,max_length=30,verbose_name='تلفن')),
            ('working_hours',models.TextField(blank=True,verbose_name='ساعات کاری')),('holidays',models.TextField(blank=True,verbose_name='تعطیلات')),
            ('map_url',models.URLField(blank=True,verbose_name='پیوند نقشه')),('image',models.ImageField(blank=True,upload_to='branches/',verbose_name='تصویر شعبه')),
            ('is_active',models.BooleanField(default=True,verbose_name='فعال'))], options={'ordering':['name'],'verbose_name':'شعبه','verbose_name_plural':'شعبه‌ها'}),
        migrations.CreateModel(name='ClinicService',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=150,verbose_name='عنوان خدمت')),
            ('description',models.TextField(blank=True,verbose_name='توضیحات')),('duration_minutes',models.PositiveSmallIntegerField(default=30,verbose_name='مدت (دقیقه)')),
            ('is_active',models.BooleanField(default=True,verbose_name='فعال'))],options={'ordering':['title'],'verbose_name':'خدمت','verbose_name_plural':'خدمات'}),
        migrations.CreateModel(name='Article',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=200,verbose_name='عنوان')),
            ('slug',models.SlugField(unique=True,verbose_name='شناسه نشانی')),('category',models.CharField(blank=True,max_length=100,verbose_name='دسته‌بندی')),
            ('excerpt',models.CharField(blank=True,max_length=300,verbose_name='خلاصه')),('body',models.TextField(verbose_name='متن مقاله')),
            ('cover',models.ImageField(blank=True,upload_to='articles/',verbose_name='تصویر شاخص')),('state',models.CharField(choices=[('draft','پیش‌نویس'),('published','منتشرشده')],default='draft',max_length=12,verbose_name='وضعیت')),
            ('published_at',models.DateTimeField(blank=True,null=True,verbose_name='زمان انتشار')),('updated_at',models.DateTimeField(auto_now=True))],options={'ordering':['-updated_at'],'verbose_name':'مقاله','verbose_name_plural':'مقالات'}),
        migrations.CreateModel(name='Exercise',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=180,verbose_name='عنوان تمرین')),
            ('body_area',models.CharField(blank=True,max_length=100,verbose_name='ناحیه بدن')),('instructions',models.TextField(blank=True,verbose_name='روش انجام')),
            ('cautions',models.TextField(blank=True,verbose_name='نکات احتیاطی')),('image',models.ImageField(blank=True,upload_to='exercises/',verbose_name='تصویر')),
            ('video_url',models.URLField(blank=True,verbose_name='پیوند ویدئو')),('is_published',models.BooleanField(default=False,verbose_name='منتشر شود'))],options={'ordering':['title'],'verbose_name':'تمرین','verbose_name_plural':'تمرین‌ها'}),
        migrations.CreateModel(name='Review',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('author_name',models.CharField(max_length=120,verbose_name='نام ارسال‌کننده')),
            ('text',models.TextField(verbose_name='متن نظر')),('rating',models.PositiveSmallIntegerField(default=5,verbose_name='امتیاز')),
            ('is_approved',models.BooleanField(default=False,verbose_name='تأیید انتشار')),('created_at',models.DateTimeField(auto_now_add=True))],options={'ordering':['-created_at'],'verbose_name':'نظر','verbose_name_plural':'نظرات'}),
        migrations.CreateModel(name='StaffMember',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('full_name',models.CharField(max_length=150,verbose_name='نام و نام خانوادگی')),
            ('title',models.CharField(blank=True,max_length=150,verbose_name='عنوان/تخصص')),('bio',models.TextField(blank=True,verbose_name='معرفی')),
            ('photo',models.ImageField(blank=True,upload_to='staff/',verbose_name='تصویر')),('is_active',models.BooleanField(default=True,verbose_name='فعال')),
            ('branches',models.ManyToManyField(blank=True,to='core.branch',verbose_name='شعبه‌ها')),
            ('services',models.ManyToManyField(blank=True,to='core.clinicservice',verbose_name='خدمات'))],options={'ordering':['full_name'],'verbose_name':'کارمند','verbose_name_plural':'کارکنان'}),
        migrations.CreateModel(name='Equipment',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=150,verbose_name='نام دستگاه')),
            ('model',models.CharField(blank=True,max_length=120,verbose_name='مدل')),('description',models.TextField(blank=True,verbose_name='توضیحات')),
            ('image',models.ImageField(blank=True,upload_to='equipment/',verbose_name='تصویر دستگاه')),('is_active',models.BooleanField(default=True,verbose_name='فعال')),
            ('branch',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.branch',verbose_name='شعبه'))],options={'ordering':['name'],'verbose_name':'دستگاه','verbose_name_plural':'تجهیزات'}),
        migrations.CreateModel(name='GalleryImage',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=150,verbose_name='عنوان تصویر')),
            ('image',models.ImageField(upload_to='gallery/',verbose_name='تصویر')),('is_published',models.BooleanField(default=False,verbose_name='نمایش در سایت')),
            ('branch',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.branch',verbose_name='شعبه'))],options={'ordering':['title'],'verbose_name':'تصویر گالری','verbose_name_plural':'گالری'}),
        migrations.CreateModel(name='ManagerAccess',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('module',models.CharField(choices=[('appointments','نوبت‌ها'),('branches','شعبه‌ها'),('services','خدمات'),('staff','کارکنان'),('equipment','تجهیزات'),('articles','مقالات'),('exercises','تمرین‌ها'),('gallery','گالری'),('reviews','نظرات'),('reports','گزارش فعالیت')],max_length=30,verbose_name='بخش')),
            ('can_view',models.BooleanField(default=True,verbose_name='مشاهده')),('can_add',models.BooleanField(default=False,verbose_name='افزودن')),
            ('can_change',models.BooleanField(default=False,verbose_name='ویرایش')),('can_delete',models.BooleanField(default=False,verbose_name='حذف')),
            ('branches',models.ManyToManyField(blank=True,to='core.branch',verbose_name='محدود به شعبه‌ها')),
            ('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='clinic_access',to=settings.AUTH_USER_MODEL))],
            options={'unique_together':{('user','module')},'verbose_name':'دسترسی مدیر','verbose_name_plural':'دسترسی‌های مدیران'}),
    ]
