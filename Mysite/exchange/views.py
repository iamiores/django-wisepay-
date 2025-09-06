from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from .forms import CustomUserCreationForm, AdForm, ProfileUpdateForm
from .models import Ad, Order, Message, User
from django.db.models import Sum
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from decimal import Decimal
from .models import UsedPromo
from django.views.decorators.csrf import csrf_exempt
from datetime import timedelta
from django.utils.timezone import now



def register(request):
    if request.method == "POST":  # користувач відправив форму
        form = CustomUserCreationForm(request.POST)
        email = request.POST.get('email')
        User = form.Meta.model
        if User.objects.filter(email=email).exists():
            form.add_error('email', 'This email is already registered.')
            form = CustomUserCreationForm() 
        elif form.is_valid():  # якщо все ок то на головну сторінку
            user = form.save()
            login(request, user)
            return redirect('home')
    else: # форма не відправлена/некоректна
        form = CustomUserCreationForm()
    return render(request, "exchange/register.html", {'form': form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, "exchange/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def home(request):
    category = request.GET.get('category', 'all')
    query = request.GET.get('q', '').strip()

    ads = Ad.objects.filter(is_active=True)

    if query:
        ads = ads.filter(Q(title__icontains=query) | Q(description__icontains=query))
    
    ads = ads.order_by('-created_at')

    if category != "all":
        ads = ads.filter(category=category)

    categories = Ad.GAME_CATEGORIES
    return render(request, 'exchange/home.html', {
        'ads': ads,
        'categories': categories,
        'selected_category': category,
        'q': query
    })


@login_required
def ad_detail(request, pk):
    ad = get_object_or_404(Ad, pk=pk)
    total_cost = None

    order = Order.objects.filter(ad=ad).filter(
        Q(buyer=request.user) | Q(seller=request.user)
    ).order_by('-created_at').first()


    if request.method == 'POST':

        # Редагування 
        if 'edit_ad' in request.POST and request.user == ad.author:
            ad.title = request.POST.get('title', ad.title)
            ad.description = request.POST.get('description', ad.description)

            price = request.POST.get('price')
            if price:
                ad.price = float(price)

            quantity = request.POST.get('quantity')
            if quantity:
                ad.quantity = int(quantity)

            ad.is_active = 'is_active' in request.POST

            if request.FILES.get('image'):
                ad.image = request.FILES['image']

            ad.save()
            messages.success(request, "Оголошення збережено!")
            return redirect('ad_detail', pk=pk)
            
                # Попередження
        # if 'message' in request.POST:
        #     text = request.POST.get('message', '').strip()
        #     if text and order:
        #         Message.objects.create(order=order, sender=request.user, text=text)
        #     elif not order:
        #         messages.error(request, "Ви не можете писати у чат без замовлення.")
        #     return redirect('ad_detail', pk=pk)

        # Покупка
        if 'quantity' in request.POST:
            quantity = int(request.POST.get('quantity', 1))

            if quantity <= 0:
                messages.error(request, "Кількість повинна бути більше нуля.")
            elif quantity > ad.quantity:
                messages.error(request, "Такої кількості товару немає в наявності.")
            else:
                total_cost = ad.price * quantity

                if request.user.balance < total_cost:
                    messages.error(request, "Недостатньо алмазів на балансі")
                else:
                    request.user.balance -= total_cost
                    request.user.save()

                    ad.quantity -= quantity
                    if ad.quantity <= 0:
                        ad.is_active = False
                    ad.save()

                    order = Order.objects.create(
                        buyer=request.user,
                        seller=ad.author,
                        ad=ad,
                        quantity=quantity,
                        price=ad.price,
                        total_price=total_cost,
                        status='in_progress'
                    )

                    Message.objects.create(
                        order=order,
                        sender=request.user,
                        text=f"{request.user.username} оформив замовлення на {quantity} шт. ({total_cost} алмазів)."
                    )

                return redirect('ad_detail', pk=pk)

        # Підтвердження
        if 'confirm_order' in request.POST and order and request.user == order.buyer:
            if order.status != 'in_progress':
                messages.error(request, "Замовлення ще не можна підтвердити.")
            else:
                order.seller.balance += order.total_price
                order.seller.save()

                order.status = 'completed'
                order.save()

            final_message = Message.objects.create(
                order=order,
                sender=request.user,
                text="Замовлення підтверджено. Гроші переведено продавцю."
            )

            deleted_count, _ = Message.objects.filter(order=order).exclude(id=final_message.id).delete()
            print(f"{deleted_count}")

            return redirect('ad_detail', pk=pk)

    return render(request, 'exchange/ad_detail.html', {
        'ad': ad,
        'order': order
    })


@login_required
def chat_list(request):
    orders = Order.objects.filter(
        Q(buyer=request.user) | Q(seller=request.user)
    ).select_related('buyer', 'seller', 'ad').order_by('-created_at')

    for order in orders:
        if order.buyer != request.user:
            order.partner_name = order.buyer.username
            order.partner_avatar = order.buyer.avatar.url
        else:
            order.partner_name = order.seller.username
            order.partner_avatar = order.seller.avatar.url

    return render(request, 'exchange/chats_list.html', {'orders': orders})

@login_required
def finances(request):
    purchases = request.user.orders_bought.all().order_by('-created_at')
    sales = request.user.orders_sold.all().order_by('-created_at')
    return render(request, 'exchange/finances.html', {
        'purchases': purchases,
        'sales': sales,
        'balance': request.user.balance
    })

@login_required
def my_ads(request):
    if request.method == 'POST':
        form = AdForm(request.POST, request.FILES)
        if form.is_valid():
            ad = form.save(commit=False)
            ad.author = request.user
            ad.save()
            return redirect('my_ads')
    else:
        form = AdForm()

    ads = Ad.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'exchange/my_ads.html', {
        'ads': ads,
        'form': form
    })


@login_required
def profile(request):
    return render(request, 'exchange/profile.html', {
        'user': request.user.username,
        'balance': request.user.balance,
        'email': request.user.email
    })

@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)        
        if form.is_valid():
            form.save()
            messages.success(request, "Профіль успішно оновлено.")
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, 'exchange/edit_profile.html', {
        'form': form
    })

@login_required
def give_dollas(request):
    if request.method == "POST":
        user = request.user
        user.balance += 1000
        user.save()
        return redirect('profile')
    return render(request, 'exchange/dolla.html')


@login_required
def delete_ad(request, ad_id):
    ad = get_object_or_404(Ad, id=ad_id)
    if ad.author != request.user:
        return redirect('my_ads')
    
    if request.method == "POST":
        ad.delete()
        return redirect('my_ads')

    return redirect('my_ads')

PROMOCODES = {
    "0": 0,            
    "HESOYAM": 250000  
}

@login_required
def apply_promo(request):
    if request.method == "POST":
        code = request.POST.get("promo", "").strip().upper()
        user = request.user

        # Чи використовував юзер промокод
        if UsedPromo.objects.filter(user=user, code=code).exists():
            messages.error(request, "Ви вже використовували цей промокод.")
            return redirect("profile")

        if code == "0":
            user.balance = Decimal("0")
            user.save()
            messages.success(request, "Баланс обнулено!")
        elif code == "HESOYAM":
            user.balance += Decimal("250000")
            user.save()
            messages.success(request, "Ви отримали 250000 монет!")
        else:
            messages.error(request, "Промокод недійсний.")
            return redirect("profile")

        # Юзер заюзав промокод
        UsedPromo.objects.create(user=user, code=code)

    return redirect("profile")



@login_required
def get_chat_messages(request, order_id):
    after = int(request.GET.get('after', 0))
    messages = Message.objects.filter(order_id=order_id, id__gt=after).order_by('id')
    data = [
        {
            'id': m.id,
            'sender': m.sender.username,
            'text': m.text,
            'is_me': m.sender == request.user
        }
        for m in messages
    ]
    return JsonResponse({'messages': data})


@login_required
def send_chat_message(request, order_id):
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if not text:
            return JsonResponse({'error': 'Empty message'})

        order = Order.objects.filter(id=order_id).first()
        if not order:
            return JsonResponse({'error': 'Order not found'})

        if order.status not in ['pending', 'in_progress']:
            return JsonResponse({'error': 'Chat is closed for this order.'})

        msg = Message.objects.create(order=order, sender=request.user, text=text)
        return JsonResponse({
            'id': msg.id,
            'sender': msg.sender.username,
            'text': msg.text,
            'is_me': True
        })

    return JsonResponse({'error': 'Invalid request'})


# /////////// Aдмінка

@login_required
def admin_chats(request):
    if not request.user.is_staff:
        return redirect('home')

    orders = Order.objects.select_related('buyer', 'seller', 'ad').order_by('-created_at')
    return render(request, 'exchange/admin_chats.html', {'orders': orders})


@login_required
def admin_chat_detail(request, order_id):
    if not request.user.is_staff:
        return redirect('home')

    order = get_object_or_404(Order, id=order_id)
    messages = order.messages.select_related('sender').all()

    return render(request, 'exchange/admin_chat_detail.html', {
        'order': order,
        'messages': messages
    })


def users_stats(request):
    data = []
    for i in range(7):  # беремо 7 останніх днів
        day = now().date() - timedelta(days=i)  # отримуємо дату дня
        count = User.objects.filter(date_joined__date=day).count()  # підрахунок скільки користувачів зареєструвалися
        data.append([day.strftime("%d.%m"), count])
    return JsonResponse(data[::-1], safe=False) # повертаємо у хронологічному порядку


def sales_stats(request):
    data = []
    for i in range(7):
        day = now().date() - timedelta(days=i)
        total = Order.objects.filter(
            status='completed',
            created_at__date=day
        ).aggregate(s=Sum('total_price'))['s'] or 0
        data.append([day.strftime("%d.%m"), float(total)])
    return JsonResponse(data[::-1], safe=False)

@login_required
def analytics(request):
    return render(request, 'exchange/analytics.html')