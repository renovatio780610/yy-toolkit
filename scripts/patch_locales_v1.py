#!/usr/bin/env python3
"""One-off locale maintenance: remove website_url, add dialog/about keys."""

from __future__ import annotations

import json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
LOCALES_DIR = ROOT / "locales"

LOCALE_PATCHES: dict[str, dict[str, str]] = {
    "zh-TW": {
        "dialogs.confirm_ok": "確定",
        "dialogs.confirm_cancel": "取消",
        "dialogs.alert_ok": "知道了",
        "about.version_line": "版本 {version}",
        "about.open_logs": "開啟記錄資料夾",
    },
    "zh-CN": {
        "dialogs.confirm_ok": "确定",
        "dialogs.confirm_cancel": "取消",
        "dialogs.alert_ok": "知道了",
        "about.version_line": "版本 {version}",
        "about.open_logs": "打开日志文件夹",
    },
    "en": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Cancel",
        "dialogs.alert_ok": "Got it",
        "about.version_line": "Version {version}",
        "about.open_logs": "Open log folder",
    },
    "ja": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "キャンセル",
        "dialogs.alert_ok": "閉じる",
        "about.version_line": "バージョン {version}",
        "about.open_logs": "ログフォルダを開く",
    },
    "ko": {
        "dialogs.confirm_ok": "확인",
        "dialogs.confirm_cancel": "취소",
        "dialogs.alert_ok": "확인",
        "about.version_line": "버전 {version}",
        "about.open_logs": "로그 폴더 열기",
    },
    "de": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Abbrechen",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Version {version}",
        "about.open_logs": "Protokollordner öffnen",
    },
    "es": {
        "dialogs.confirm_ok": "Aceptar",
        "dialogs.confirm_cancel": "Cancelar",
        "dialogs.alert_ok": "Entendido",
        "about.version_line": "Versión {version}",
        "about.open_logs": "Abrir carpeta de registros",
    },
    "fr": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Annuler",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Version {version}",
        "about.open_logs": "Ouvrir le dossier des journaux",
    },
    "it": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Annulla",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Versione {version}",
        "about.open_logs": "Apri cartella log",
    },
    "pt-BR": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Cancelar",
        "dialogs.alert_ok": "Entendi",
        "about.version_line": "Versão {version}",
        "about.open_logs": "Abrir pasta de logs",
    },
    "nl": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Annuleren",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Versie {version}",
        "about.open_logs": "Logmap openen",
    },
    "pl": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Anuluj",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Wersja {version}",
        "about.open_logs": "Otwórz folder dziennika",
    },
    "cs": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Zrušit",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Verze {version}",
        "about.open_logs": "Otevřít složku protokolů",
    },
    "ro": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Anulare",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Versiunea {version}",
        "about.open_logs": "Deschide folderul jurnal",
    },
    "ru": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Отмена",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Версия {version}",
        "about.open_logs": "Открыть папку журналов",
    },
    "sv": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Avbryt",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Version {version}",
        "about.open_logs": "Öppna loggmappen",
    },
    "fi": {
        "dialogs.confirm_ok": "OK",
        "dialogs.confirm_cancel": "Peruuta",
        "dialogs.alert_ok": "OK",
        "about.version_line": "Versio {version}",
        "about.open_logs": "Avaa lokikansio",
    },
}


def _set_nested(data: dict, dotted_key: str, value: str) -> None:
    parts = dotted_key.split(".")
    node = data
    for part in parts[:-1]:
        child = node.setdefault(part, {})
        if not isinstance(child, dict):
            raise TypeError(f"Expected dict at {part} in {dotted_key}")
        node = child
    node[parts[-1]] = value


def patch_locale(code: str) -> None:
    path = LOCALES_DIR / f"{code}.json"
    with path.open(encoding="utf-8-sig") as handle:
        data = json.load(handle)

    marketing = data.get("marketing")
    if isinstance(marketing, dict):
        marketing.pop("website_url", None)

    patch = LOCALE_PATCHES.get(code, LOCALE_PATCHES["en"])
    for key, value in patch.items():
        _set_nested(data, key, value)

    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    for path in sorted(LOCALES_DIR.glob("*.json")):
        patch_locale(path.stem)
        print(f"  patched {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
