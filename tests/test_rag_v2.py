"""RAG V2 evaluation and regression tests."""

from intellidesk_ai.rag_v2 import (
    RAGV2Chunk,
    chunk_markdown_with_headings,
    hybrid_rerank,
    synthesize_fallback_answer,
    validate_rag_citations,
)
from intellidesk_ai.structured import Citation, RAGAnswer

VPN_DOC = """# VPN Troubleshooting Guide

## VPN Escalation Requirements
When escalating an unresolved VPN issue, include:
- Device type
- Operating system
- VPN client version
- Exact error message
- Troubleshooting steps already attempted
- Time of occurrence

## Slow VPN Connection
If the VPN connects but is slow:
1. Test normal internet speed without the VPN.
2. Disconnect and reconnect to the VPN.
3. Check if other users are experiencing the same issue.
4. Record the measured speed and time of day.
"""

PRINTER_DOC = """# Printer Troubleshooting Guide

## Printer Not Detected
If a printer is not detected:
- Verify driver installation on the workstation.
- Confirm OS compatibility and install the approved driver.
- Restart both the printer and the workstation.

## Paper Jam
If there is a paper jam:
- Power off the printer before opening the tray.
- Gently remove jammed paper without tearing it.
- Close all covers and power the printer back on.
"""


def _build_chunks() -> list[RAGV2Chunk]:
    chunks: list[RAGV2Chunk] = []
    for doc_id, title, text in [
        ("src-vpn", "vpn_troubleshooting.md", VPN_DOC),
        ("src-printer", "printer.md", PRINTER_DOC),
    ]:
        for idx, (heading, chunk_text) in enumerate(chunk_markdown_with_headings(text)):
            chunks.append(
                RAGV2Chunk(
                    source_id=doc_id,
                    source_title=title,
                    chunk_id=f"{doc_id}-{idx}",
                    section_heading=heading,
                    text=chunk_text,
                )
            )
    return chunks


def test_rag_v2_six_mandatory_evaluation_questions() -> None:
    chunks = _build_chunks()

    # 1. Escalating an unresolved VPN issue
    r1 = hybrid_rerank(
        "What information should be included when escalating an unresolved VPN issue?",
        chunks,
        {},
        top_k=2,
    )
    a1 = synthesize_fallback_answer(
        "What information should be included when escalating an unresolved VPN issue?", r1
    )
    assert a1.evidence_status == "supported"
    assert a1.citations[0].source_title == "vpn_troubleshooting.md"
    for term in ("device type", "operating system", "vpn client version", "error message"):
        assert term in a1.answer.lower()

    # 2. VPN connects but is slow
    r2 = hybrid_rerank(
        "What should I do when the VPN connects but is slow?",
        chunks,
        {},
        top_k=2,
    )
    a2 = synthesize_fallback_answer("What should I do when the VPN connects but is slow?", r2)
    assert a2.evidence_status == "supported"
    assert a2.citations[0].source_title == "vpn_troubleshooting.md"
    assert "normal internet" in a2.answer.lower()
    assert "reconnect" in a2.answer.lower()

    # 3. Printer not detected
    r3 = hybrid_rerank(
        "How do I troubleshoot a printer that is not detected?",
        chunks,
        {},
        top_k=2,
    )
    a3 = synthesize_fallback_answer("How do I troubleshoot a printer that is not detected?", r3)
    assert a3.evidence_status == "supported"
    assert a3.citations[0].source_title == "printer.md"
    assert "driver" in a3.answer.lower()
    assert "restart" in a3.answer.lower()

    # 4. Paper jam
    r4 = hybrid_rerank("What should I do when there is a paper jam?", chunks, {}, top_k=2)
    a4 = synthesize_fallback_answer("What should I do when there is a paper jam?", r4)
    assert a4.evidence_status == "supported"
    assert a4.citations[0].source_title == "printer.md"
    assert "jammed paper" in a4.answer.lower() or "paper jam" in a4.answer.lower()

    # 5. VPN compensation policy (unsupported)
    r5 = hybrid_rerank("What is the VPN compensation policy?", chunks, {}, top_k=2)
    a5 = synthesize_fallback_answer("What is the VPN compensation policy?", r5)
    assert a5.evidence_status == "insufficient_evidence"
    assert a5.citations == []

    # 6. Completely uncovered question
    r6 = hybrid_rerank("What is the company cafeteria lunch menu?", chunks, {}, top_k=2)
    a6 = synthesize_fallback_answer("What is the company cafeteria lunch menu?", r6)
    assert a6.evidence_status == "insufficient_evidence"
    assert a6.citations == []


def test_rag_v2_citation_validation_deduplicates_and_rejects_hallucinated_citations() -> None:
    chunks = _build_chunks()
    valid_chunk = chunks[0]
    raw = RAGAnswer(
        answer="Include device type and OS.",
        evidence_status="supported",
        citations=[
            Citation(
                source_id=valid_chunk.source_id,
                source_title=valid_chunk.source_title,
                chunk_id=valid_chunk.chunk_id,
                quote="Device type",
            ),
            Citation(
                source_id=valid_chunk.source_id,
                source_title=valid_chunk.source_title,
                chunk_id=valid_chunk.chunk_id,
                quote="Duplicate",
            ),
            Citation(
                source_id="fake-src",
                source_title="fake.md",
                chunk_id="fake-chunk",
                quote="Hallucinated",
            ),
        ],
    )
    validated = validate_rag_citations(raw, [valid_chunk])
    assert validated.evidence_status == "supported"
    assert len(validated.citations) == 1
    assert validated.citations[0].chunk_id == valid_chunk.chunk_id
