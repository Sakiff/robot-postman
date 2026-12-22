# Robot poçtalyonun son 10 faizi

Robotun başlanğıc nöqtəsini, çatdırılma ünvanını və batareyasında qalan enerjini seçirsən. Tətbiq robotun ünvana hansı yolla çata biləcəyini, harada batareyanı dolduracağını və sonda nə qədər enerjinin qalacağını göstərir. Nəticə sifariş nömrəsi ilə saxlanılır.

## İlk dəfə işə salmaq

Repozitoriyanı klonladıqdan sonra terminalı `robot-postman` qovluğunda, bu README faylının olduğu yerdə aç. Aşağıdakı iki üsuldan birini seç.

### Windows-da Docker-siz

Kompüterdə **PostgreSQL 18** və **Python 3.12** olmalıdır. Python 3.12 Windows Python Launcher (`py`) vasitəsilə görünməlidir. Kompüterdə `uv` varsa, o da Python mühitini hazırlaya bilər.

PowerShell-də yalnız bu əmri işlət:

```powershell
.\robot.cmd
```

İlk açılış Python paketlərini quraşdırır və ayrıca yerli baza yaradır. Paketlərin yüklənməsi üçün internet lazımdır. Sonrakı açılışlar üçün yenə eyni əmri işlət. Dayandırmaq üçün açıq terminalda **Ctrl+C** bas.

### Docker ilə

**Docker Desktop** və ya **Docker Engine və Compose** işlək vəziyyətdə olmalıdır. Layihə qovluğunda bu əmri işlət:

```sh
docker compose up --build
```

İlk açılışda Docker lazım olan paketləri yükləyir, tətbiqi yığır və bazanı hazırlayır. Dayandırmaq üçün `docker compose down` işlət.

## Tətbiqi açmaq

Terminalda serverin başladığını görəndə [Robot poçtalyonu brauzerdə aç](http://127.0.0.1:8000/). Veb interfeys və backend eyni əmrlə başlayır. [API sənədləri](http://127.0.0.1:8000/docs) eyni serverdədir.

## PostgreSQL serveri olmadan demo / deploy

Layihənin əsas verilənlər bazası **PostgreSQL 18**-dir. `DATABASE_URL`
dəyişəni verildikdə tətbiq PostgreSQL ilə işləyir. Xarici baza xidmətinə ehtiyac
olmayan demo variantında isə dəyişəni vermə: tətbiq eyni xəritə və sxemlə
müvəqqəti, yaddaşdaxili SQLite rejimini avtomatik başladır.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:api --host 0.0.0.0 --port 8000
```

Docker image-i ayrıca DB konteyneri olmadan da işlətmək mümkündür:

```sh
docker build -t robot-postman:demo .
docker run --rm -p 127.0.0.1:8000:8000 robot-postman:demo
```

Demo rejimində sifariş tarixçəsi yalnız cari server prosesinin yaddaşında
qalır. Server yenidən başladıldıqda tarixçə silinir. Bu rejimdə bir worker
istifadə et. Lokal PostgreSQL rejimi və Docker Compose qaydası dəyişməyib.
