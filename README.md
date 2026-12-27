# TalabaHub — Talabalar boshqaruv tizimi

Bu loyiha dastlabki konsol ko‘rinishidagi Student Management System funksiyalarini o‘zbek tilidagi Flask veb-ilovasiga aylantiradi.

## Imkoniyatlar

- Talaba qo‘shish, ko‘rish, qidirish, tahrirlash va o‘chirish.
- Talaba ID raqami takrorlanishini tekshirish.
- Talabaning yo‘nalishi va o‘qiyotgan fanini alohida kiritish, ko‘rish va tahrirlash.
- Oraliq nazorat (30 ball), joriy nazorat (30 ball) va yakuniy nazorat (40 ball) natijalarini kiritish.
- Jami 100 ballni avtomatik hisoblash va 5 ballik ko‘rinishdagi yakuniy bahoni chiqarish.
- Ism, ID, yo‘nalish yoki fan bo‘yicha qidirish.
- Yosh, semestr va har bir nazorat ballarini belgilangan oraliqda tekshirish.
- Jami talabalar, yo‘nalishlar soni va o‘rtacha ball statistikasi.
- Talabalar ro‘yxatini CSV formatida yuklab olish.
- Ma’lumotlarni SQLite bazasida saqlash.
- Eski `students.json` faylidagi ma’lumotlarni yangi baza bo‘sh bo‘lsa avtomatik import qilish.
- Telefon va kompyuter ekranlariga mos interfeys.

## Talablar

- Python 3.10 yoki undan yangi versiya.
- Flask (`requirements.txt` orqali o‘rnatiladi).

## Windows / PyCharm orqali ishga tushirish

1. Loyihaning papkasini PyCharm'da oching.
2. Terminalda virtual muhit yarating:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Kutubxonani o‘rnating:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Ilovani ishga tushiring:

   ```powershell
   python app.py
   ```

5. Brauzerda quyidagi manzilni oching: http://127.0.0.1:5000

## Ma’lumotlar qayerda saqlanadi?

SQLite bazasi birinchi ishga tushishda `instance/students.db` manzilida avtomatik yaratiladi. Agar eski konsol loyihasidagi `students.json` fayli shu loyiha papkasiga qo‘yilgan bo‘lsa va yangi baza hali bo‘sh bo‘lsa, yozuvlar avtomatik ko‘chiriladi. JSON fayl o‘chirilmaydi.

## GitHub'ga yuklashdan oldin

- `.venv/`, `instance/*.db` va shaxsiy talabalar ma’lumotlarini GitHub'ga yuklamang.
- `SECRET_KEY` ni internetga chiqariladigan serverda muhit o‘zgaruvchisi orqali belgilang.
- Bu o‘quv maqsadidagi mahalliy demo. Haqiqiy talabalar ma’lumotlarini saqlashdan oldin autentifikatsiya, rollar, CSRF himoyasi, zaxira nusxa va HTTPS sozlang.

## Manba haqida

Ushbu veb-versiya foydalanuvchi taqdim etgan Student Management System konsol dasturidagi funksional talablar asosida mustaqil Flask implementatsiyasi sifatida tayyorlandi. Asl o‘quv loyihasi: https://github.com/HimanshuDabralDev/student-management-system. Asl muallif va loyiha havolasini README yoki GitHub tavsifida saqlang; upstream omborida alohida litsenziya fayli ko‘rinmagani sababli uning kodini litsenziyasiz deb yoki MIT deb ko‘rsatmang.


## Baholash tartibi

Hozirgi loyiha sozlamasida jami ball quyidagicha hisoblanadi:

- Oraliq nazorat: 0–30 ball
- Joriy nazorat: 0–30 ball
- Yakuniy nazorat: 0–40 ball
- Jami: uchala natijaning yig‘indisi, maksimum 100 ball.

Yakuniy baho uchun ko‘rsatiladigan ichki mezon: 86–100 = A’lo (5), 71–85 = Yaxshi (4), 55–70 = Qoniqarli (3), 0–54 = Qoniqarsiz (2). Bu loyiha ichidagi sozlama; o‘qituvchi yoki ta’lim muassasasi boshqa taqsimot ishlatsa, ball chegaralarini `app.py` va formadagi maksimumlarni moslashtirish kerak.
