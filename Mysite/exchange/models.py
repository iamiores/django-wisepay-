from django.db import models
from django.contrib.auth.models import AbstractUser, User
from django.contrib.auth import get_user_model
from django.conf import settings

# Create your models here.
class User(AbstractUser):
    email = models.EmailField(unique=True, blank=False)  
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    avatar = models.ImageField(upload_to='avatars/', default='avatars/user.png')

    def __str__(self):
        return self.username

class Ad(models.Model):
    GAME_CATEGORIES = [
        ('CS', 'Counter-Strike 2'),
        ('ROBLOX', 'Roblox'),
        ('BRAWL', 'Brawl Stars'),
        ('MINE', 'Minecraft'),
        ('FORT', 'Fortnite'),
    ]

    title = models.CharField("Назва", max_length=255)
    description = models.TextField("Опис")
    price = models.DecimalField("Ціна", max_digits=10, decimal_places=2)
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    category = models.CharField("Гра", max_length=20, choices=GAME_CATEGORIES)
    created_at = models.DateTimeField("Дата створення", auto_now_add=True)
    image = models.ImageField("Зображення", upload_to='ads/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Оголошення"
        verbose_name_plural = "Оголошення"

    def save(self, *args, **kwargs):
        if self.quantity <= 0:
            self.is_active = False
        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.title} ({self.get_category_display()})"

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Очікує підтвердження'),
        ('in_progress', 'В процесі'),
        ('completed', 'Завершено'),
        ('cancelled', 'Cкасовано'),
    ]

    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders_bought')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders_sold')
    ad = models.ForeignKey(Ad, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # ціна за штуку
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Замовлення #{self.id} — {self.buyer.username} -> {self.seller.username}"

class Message(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class UsedPromo(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code = models.CharField(max_length=50)
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'code')

    def __str__(self):
        return f"{self.user} - {self.code}"
