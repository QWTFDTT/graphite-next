# Graphite Next

[![Release](https://img.shields.io/github/v/release/QWTFDTT/graphite-next?label=release)](https://github.com/QWTFDTT/graphite-next/releases/latest)
[![Tests](https://github.com/QWTFDTT/graphite-next/actions/workflows/ci.yml/badge.svg)](https://github.com/QWTFDTT/graphite-next/actions/workflows/ci.yml)
![Android 9+](https://img.shields.io/badge/Android-9%2B-3DDC84)
[![GPLv3](https://img.shields.io/badge/license-GPLv3-blue)](LICENSE)

Android-клиент для подключения к своему VPN-серверу через VK TURN и VK Teams. Управление подключением, маршрутизацией приложений и доступами к серверу — в одном приложении.

## Скачать

**[Последняя версия → GitHub Releases](https://github.com/QWTFDTT/graphite-next/releases/latest)**

Текущий выпуск: **1.0.2 · 27 декабря 2026**.

| Сборка | Для каких устройств | Скачать |
| --- | --- | --- |
| **ARM64** | Большинство современных телефонов, включая современные Xiaomi | [APK](https://github.com/QWTFDTT/graphite-next/releases/download/v1.0.2/Graphite-Next-1.0.2-arm64-v8a.apk) |
| ARMv7 | 32-битные Android-устройства | [APK](https://github.com/QWTFDTT/graphite-next/releases/download/v1.0.2/Graphite-Next-1.0.2-armeabi-v7a.apk) |
| x86_64 | Совместимые устройства и эмуляторы | [APK](https://github.com/QWTFDTT/graphite-next/releases/download/v1.0.2/Graphite-Next-1.0.2-x86_64.apk) |
| Universal | Все три архитектуры в одном, более крупном APK | [APK](https://github.com/QWTFDTT/graphite-next/releases/download/v1.0.2/Graphite-Next-1.0.2-universal.apk) |

Android **9 и новее**. Если архитектура неизвестна, выбирайте Universal. Исходники сборки, SHA-256 и отчёт проверок находятся в том же релизе.

## Что изменилось в 1.0.2

- Ошибка получения TURN-данных одной группы больше не отменяет запросы остальных групп.
- Ответ от завершённого процесса не отправляется в новый процесс подключения.
- Недостающие гостевые группы получают ограниченный ручной повтор без обхода пауз и ограничений провайдера.
- Перенесена совместимая защита TARVIS v24: запоздалая ошибка старых учётных данных не сбрасывает уже обновлённые данные.
- Диагностика показывает реально выбранный транспорт и источник TURN.

[История изменений](CHANGELOG.md) · [Подробности выпуска и проверок](docs/releases/1.0.2.md)

## Обновление

**С Graphite Next 1.0.x:** установите новый APK поверх приложения. Не удаляйте старую версию и не очищайте данные: идентификатор `net.graphite.next` и ключ подписи сохранены. После установки переподключите VPN.

Встроенная проверка обновлений использует стабильные релизы этого репозитория. Автоматическая проверка по умолчанию выполняется раз в 12 часов; ручную проверку можно запустить в приложении. Появление релиза не означает автоматическую установку без подтверждения Android.

**Со старого Graphite с другим пакетом:** Graphite Next устанавливается отдельно. Сначала сохраните и импортируйте свою подписку, проверьте подключение и только затем решайте, удалять ли старое приложение. Одновременно активен только один Android VPN.

## Сборка и проверка

Требуются JDK 21, Go из `go_client/go.mod`, Android SDK 37.2, Build Tools 37.0.0 и NDK 29.0.14206865.

```bash
(cd go_client && go test -race -count=1 ./...)
go test -race -count=1 ./server/...
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
bash ./gradlew --no-daemon :app:testDebugUnitTest
bash ./gradlew --no-daemon :app:lintRelease
bash ./gradlew --no-daemon :app:assembleRelease
```

Для хостов с небольшим объёмом памяти: [поэтапная сборка](docs/BUILD-LOW-MEMORY.md). Готовые release APK подписываются сохранённым ключом владельца. Приватный ключ и его пароли в репозиторий и GitHub Actions не передаются.

Выпуск проверен автоматическими тестами и проверкой подписанных APK. Число одновременно работающих потоков зависит также от сети, TURN-провайдера и устройства; работа всех 80 потоков на реальном телефоне не заявляется как подтверждённая.

## Лицензия и происхождение

[GPLv3](LICENSE). Graphite Next основан на [Graphite](https://github.com/QWTFDTT/graphite-vk); исходное описание сохранено в [README-upstream.md](README-upstream.md). Совместимое исправление обработки устаревших TURN-данных перенесено из [WDTT-Plus / TARVIS v24](https://github.com/Ivan4537/WDTT-Plus/commit/838e36beaa97d08c12c1448d9c9d97918eed78d3). Сохранены исходная лицензия и атрибуция.
