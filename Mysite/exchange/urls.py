from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'), 
    path('login/', views.login_view, name='login'), 
    path('logout/', views.logout_view, name='logout'),  
    path('register/', views.register, name='register'), 
    path('ad/<int:pk>/', views.ad_detail, name='ad_detail'),
    path('finances/', views.finances, name='finances'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('givedollas/', views.give_dollas, name='dolla'),
    path('myads/', views.my_ads, name='my_ads'),
    path('ad/<int:ad_id>/delete/', views.delete_ad, name='delete_ad'),
    path('chats/', views.chat_list, name='chat_list'),
    path("apply_promo/", views.apply_promo, name="apply_promo"),
    path('chat/<int:order_id>/messages/', views.get_chat_messages, name='get_chat_messages'),
    path('chat/<int:order_id>/send/', views.send_chat_message, name='send_chat_message'),
    path('moderator/chats/', views.admin_chats, name='admin_chats'),
    path('moderator/chats/<int:order_id>/', views.admin_chat_detail, name='admin_chat_detail'),
    path('analytics/', views.analytics, name='analytics'),
    path("api/stats/users/", views.users_stats, name="users_stats"),
    path("api/stats/sales/", views.sales_stats, name="sales_stats"),
]