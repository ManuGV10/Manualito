from __future__ import annotations

from app.models.manual_page import ManualPage
from app.services.chunking_service import ChunkerService, ChunkingConfig


def build_page(*, page_id: int, page_number: int, text: str) -> ManualPage:
    return ManualPage(
        id=page_id,
        manual_id=99,
        page_number=page_number,
        clean_text=text,
        ocr_text=text,
        image_path=f"page-{page_number}.png",
    )


def test_chunk_page_preserves_page_metadata_and_offsets():
    text = (
        "Primera regla del juego. Segunda regla del juego. Tercera regla del juego.\n\n"
        "Cuarta regla del juego. Quinta regla del juego. Sexta regla del juego."
    )
    page = build_page(page_id=5, page_number=3, text=text)
    service = ChunkerService(
        ChunkingConfig(
            min_tokens=5,
            target_tokens=8,
            max_tokens=12,
            overlap_tokens=2,
            model_name="cl100k_base",
        )
    )

    chunks = service.chunk_page(page)

    assert len(chunks) >= 2
    assert all(chunk.manual_id == 99 for chunk in chunks)
    assert all(chunk.page_id == 5 for chunk in chunks)
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert all(0 <= chunk.start_offset < chunk.end_offset <= len(text) for chunk in chunks)
    assert all(text[chunk.start_offset:chunk.end_offset] == chunk.text for chunk in chunks)


def test_chunk_pages_sorts_by_page_number_and_never_merges_pages():
    page_two = build_page(
        page_id=2,
        page_number=2,
        text="Pagina dos. Texto suficiente para formar chunks pequeños y trazables.",
    )
    page_one = build_page(
        page_id=1,
        page_number=1,
        text="Pagina uno. Texto suficiente para formar chunks pequeños y trazables.",
    )
    service = ChunkerService(
        ChunkingConfig(
            min_tokens=3,
            target_tokens=6,
            max_tokens=10,
            overlap_tokens=1,
            model_name="cl100k_base",
        )
    )

    chunks = service.chunk_pages([page_two, page_one])

    page_numbers = [chunk.page_number for chunk in chunks]
    assert page_numbers == sorted(page_numbers)
    assert {chunk.page_number for chunk in chunks} == {1, 2}
    assert all(chunk.page_number == 1 for chunk in chunks if chunk.page_id == 1)
    assert all(chunk.page_number == 2 for chunk in chunks if chunk.page_id == 2)
