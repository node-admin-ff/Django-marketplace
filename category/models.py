from django.db import models
from django.utils.text import slugify
from django.core.exceptions import ValidationError

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(
        unique=True,
        allow_unicode=True,
        blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children'
    )

    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'

    def __str__(self):
        # Admin panelda va iyerarxiyada adashmaslik uchun: "Elektronika -> Smartfonlar" ko'rinishida chiqaradi
        full_path = [self.name]
        k = self.parent
        while k is not None:
            full_path.append(k.name)
            k = k.parent
        return ' -> '.join(reversed(full_path))

    def clean(self):
        """Ma'lumotlar to'g'riligini tekshirish (Validation)"""
        super().clean()
        # Cheksiz siklning oldini olish: Kategoriya o'z-o'ziga parent bo'lishini taqiqlash
        if self.parent and self.id and self.parent.id == self.id:
            raise ValidationError({
                'parent': "Kategoriya o'z-o'ziga ota (parent) bo'la olmaydi!"
            })

    def save(self, *args, **kwargs):
        # Ma'lumotlarni saqlashdan oldin qat'iy tekshiruvdan o'tkazamiz
        self.full_clean()
        
        # Har safar nom o'zgarganda slug'ni ham xavfsiz va dynamic tarzda yangilash
        base_slug = slugify(self.name, allow_unicode=True)
        queryset = Category.objects.filter(slug__startswith=base_slug)
        if self.id:
            queryset = queryset.exclude(id=self.id)
            
        # Agar xuddi shunday slug bazada mavjud bo'lsa, oxiriga dynamic indeks qo'shadi (To'qnashuv oldini oladi)
        if queryset.exists():
            self.slug = f"{base_slug}-{queryset.count() + 1}"
        else:
            self.slug = base_slug

        super().save(*args, **kwargs)

