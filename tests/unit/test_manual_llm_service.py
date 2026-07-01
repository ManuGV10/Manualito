from __future__ import annotations

from app.services.manual_llm_service import CURRENT_SUMMARY_VERSION, ManualLLMService
from tests.factories import build_manual, build_summary, utc_now


def test_summary_is_valid_when_versions_and_timestamp_match():
    indexed_at = utc_now()
    manual = build_manual(manual_id=11)
    manual.rag_index_version = 7
    manual.rag_last_indexed_at = indexed_at
    summary = build_summary(
        manual_id=11,
        rag_index_version=7,
        rag_last_indexed_at=indexed_at,
        summary_version=CURRENT_SUMMARY_VERSION,
    )

    assert ManualLLMService._is_summary_valid(manual, summary) is True


def test_summary_is_invalid_when_rag_index_changes():
    indexed_at = utc_now()
    manual = build_manual(manual_id=11)
    manual.rag_index_version = 8
    manual.rag_last_indexed_at = indexed_at
    summary = build_summary(
        manual_id=11,
        rag_index_version=7,
        rag_last_indexed_at=indexed_at,
        summary_version=CURRENT_SUMMARY_VERSION,
    )

    assert ManualLLMService._is_summary_valid(manual, summary) is False


def test_summary_is_invalid_when_summary_version_changes():
    indexed_at = utc_now()
    manual = build_manual(manual_id=11)
    manual.rag_index_version = 7
    manual.rag_last_indexed_at = indexed_at
    summary = build_summary(
        manual_id=11,
        rag_index_version=7,
        rag_last_indexed_at=indexed_at,
        summary_version=CURRENT_SUMMARY_VERSION - 1,
    )

    assert ManualLLMService._is_summary_valid(manual, summary) is False
