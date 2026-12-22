# Tələblər və qəbul meyarları

Enerji tam vahidlərlə ölçülür. Batareyanın tutumu 20-dir. Yollar istiqamətlidir və hər yolun enerji xərci müsbətdir. Robot enerjisi tam çatanda yolu keçə bilər. Doldurma məntəqəsindən yola çıxanda batareya tam dolur. Ünvanda səfər bitir.

| № | İstifadəçi kimi istəyirəm ki… | Qəbul meyarları |
|---|---|---|
| 1 | Birbaşa çatdırılmanın mümkünlüyünü öyrənim ki, robotu yola sala bilim. | Birbaşa yola enerji çatırsa həmin yol qaytarılır. Enerji tam bərabərdirsə ünvanda 0 göstərilir. S1. Demo xəritəsində B-dən C-yə 15 vahidlə birbaşa gedilə bilir. |
| 2 | Birbaşa yol əlçatmaz olanda doldurma dayanacağını görüm ki, çatdırılmanı planlaşdıra bilim. | S2-də C, S5-də D seçilir. S3 və S4-də boş marşrut və “Çatdırılma üçün mümkün marşrut yoxdur” mesajı qaytarılır. Demo xəritəsində A → B və B → A birbaşa yollarının xərci 22-dir. Tam batareya ilə də robot doldurma məntəqəsindən keçməlidir. |
| 3 | Sifariş yaradım ki, hesablanmış nəticəni nömrəsi ilə tapa bilim. | Xəritədə mövcud nöqtələr və 0–20 enerji ilə sorğu unikal nömrə və 201 qaytarır. Mümkün və mümkünsüz planlar saxlanır. Boş və ya səhv sahə, naməlum nöqtə, diapazondan kənar enerji 422 qaytarır və sifariş yaranmır. |
| 4 | Xəritəyə baxım ki, başlanğıcı və ünvanı seçə bilim. | Məntəqələrin identifikatoru, doldurma imkanı, yolların istiqaməti və xərci görünür. Əks yol ayrıca təyin edilir və öz enerji xərci görünür. Məsələn, B → C 15 vahid, C → B 21 vahiddir. Boş xəritə iki boş siyahı qaytarır. |
| 5 | Hər dayanacaqda qalan enerjini görüm ki, doldurmanın səbəbini izah edə bilim. | Gəliş enerjisi əvvəlki çıxış enerjisindən yol xərcini çıxmaqla alınır. Gəliş və çıxış ayrıca göstərilir. 0 düzgün nəticədir. Mümkünsüz marşrutda dayanacaqlar siyahısı boşdur. |
| 6 | Sifariş nömrəsi ilə nəticəyə baxım ki, sifarişi təkrar yaratmayım. | Mövcud nömrə üçün ilkin giriş və eyni saxlanmış nəticə görünür. Mümkünsüz marşrutun mesajı saxlanır. Mövcud olmayan nömrə 404 və “Sifariş tapılmadı” qaytarır. |
| 7 | Tarixçəyə baxım ki, nömrəsini unutduğum sifarişi tapım. | Nömrə, başlanğıc, ünvan və marşrutun tapılıb-tapılmadığı göstərilir. Sıra yaranma nömrəsinə görə azalandır. Boş tarixçə 200 və [] qaytarır. |
| 8 | Başqa başlanğıc enerjisini sınayım ki, əlavə doldurmanın nəticəsini görüm. | Mövcud sifarişin nöqtələri ilə 0–20 enerji arasında təkrar hesablanır. S3 xəritəsində 9-dan 10-a keçid A → C → B verir. İlkin nəticə və tarixçənin uzunluğu eyni qalır. |
| 9 | Robotu xəritədə izləyim ki, hansı yolla getdiyini və harada dayandığını görüm. | Marşrut tapılanda robot başlanğıcdan ünvana doğru həmin yol üzrə hərəkət edir. Doldurma dayanacağında dayanır və enerji dəyişikliyi görünür. Yol tapılmasa, robot başlanğıc nöqtəsində qalır. «Təkrar göstər» düyməsi yeni sifariş yaratmadan animasiyanı yenidən oynadır. |
| 10 | Enerjini səhv yazanda nəyi düzəltməli olduğumu bilim ki, sifarişi düzgün göndərə bilim. | Məsələn, 21 daxil ediləndə enerjinin 0–20 arası tam ədəd olmalı olduğu sahənin altında yazılır və sifariş yaranmır. Dəyər dəyişdiriləndə xəta mesajı təmizlənir. |

## Çətin hissə üçün Given–When–Then

Hər sətirdə yalnız sadalanan yollar mövcuddur. B ünvan, C və D göstərildiyi hallarda doldurma məntəqələridir. Testlər `tests/test_planner.py` faylındadır.

| Test | Given — ilkin vəziyyət | When — istifadəçinin əməli | Then — yoxlanılan nəticə |
|---|---|---|---|
| S1 | A→B 10, başlanğıc enerjisi 10 | A-dan B-yə marşrut istə | A→B, ünvanda 0 |
| S2 | A→B 12, A→C 10, C→B 15, enerji 10 | A-dan B-yə marşrut istə | A→C→B, C-də 0→20, B-də 5 |
| S3 | S2 xəritəsi, enerji 9 | Eyni sorğunu göndər | Marşrut və dayanacaqlar boşdur, mümkünsüzlük mesajı göstərilir |
| S4 | S2 xəritəsində C→B 21, enerji 10 | A-dan B-yə marşrut istə | C-yə çatmaq mümkündür, son yol tutumu aşır. Tam marşrut yoxdur |
| S5 | S4-ə A→D 8 və D→B 18 əlavə edilib, enerji 10 | A-dan B-yə marşrut istə | A→D→B, D-də 2→20, B-də 2 |

Demo xəritəsində D olduğuna görə A-da 9 vahidlə marşrut mümkündür. S3-ü nümayiş etdirmək üçün müvafiq unit testi göstərin və ya demo xəritəsində 7 vahidlə sorğu göndərin.
