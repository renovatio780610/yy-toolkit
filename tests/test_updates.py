"""Tests for Windows Update outcome helpers."""

from __future__ import annotations

from backend import updates as updates_mod


def test_updates_goal_met_disable(monkeypatch) -> None:
    monkeypatch.setattr(updates_mod, "get_updates_state_from_registry", lambda: "off")
    assert updates_mod.updates_goal_met(True) is True


def test_updates_goal_met_enable(monkeypatch) -> None:
    monkeypatch.setattr(updates_mod, "get_updates_state_from_registry", lambda: "on")
    assert updates_mod.updates_goal_met(False) is True


def test_updates_goal_not_met(monkeypatch) -> None:
    monkeypatch.setattr(updates_mod, "get_updates_state_from_registry", lambda: "on")
    assert updates_mod.updates_goal_met(True) is False


def test_consolidate_update_notes_merges_waasmedic(monkeypatch) -> None:
    monkeypatch.setattr(
        updates_mod,
        "service_label",
        lambda name: "Windows Update 修復服務" if name == "WaaSMedicSvc" else name,
    )
    monkeypatch.setattr(
        updates_mod,
        "t",
        lambda key, **kwargs: "WaaS 受保護" if key == "progress.updates_note_waasmedic_protected" else key,
    )
    raw = [
        "無法調整「Windows Update 修復服務」：這一步沒成功，但多半不影響你要的功能",
        "無法調整「Windows Update 修復服務」：Windows 擋住了這項修改（權限不足，多半是系統自己保護的項目）",
        "無法調整「Windows Update 修復服務」：Windows 擋住了這項修改（權限不足，多半是系統自己保護的項目）",
    ]
    assert updates_mod.consolidate_update_notes(raw) == ["WaaS 受保護"]


def test_consolidate_update_notes_keeps_other_errors(monkeypatch) -> None:
    monkeypatch.setattr(updates_mod, "service_label", lambda name: name)
    monkeypatch.setattr(updates_mod, "t", lambda key, **kwargs: key)
    other = "無法調整「Windows Update」：timeout"
    assert updates_mod.consolidate_update_notes([other]) == [other]
