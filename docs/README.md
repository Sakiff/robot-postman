# Layihənin sənədləri

Tətbiqin məqsədi və təmiz klondan başlatma addımları [əsas README-də](../README.md) verilir.

## Texniki sənədlər

- [İstifadəçi hekayələri və qəbul meyarları](requirements.md)
- [Arxitektura qərarı](adr-001.md) və [texnologiya qərarı](adr-002.md)
- [C4 diaqramları](c4.md)
- [Asılılıqlar və lisenziyalar](dependencies.md)

## Testlər

Layihənin kökündə:

```sh
docker compose --profile test run --build --rm tests
```

Docker-siz test üçün Python 3.12 mühitində `python -m pip install -r requirements-dev.txt` işlət. Yalnız marşrut testlərini `python -m pytest tests/test_planner.py` ilə işə salmaq olar. Tam test dəsti üçün `DATABASE_URL` dəyişənini adı `_test` ilə bitən ayrıca PostgreSQL bazasına yönəlt, sonra `alembic upgrade head` və `python -m pytest --cov=app` işlət.
