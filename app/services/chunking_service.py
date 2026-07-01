" Servicio para dividir páginas en chunks trazables. "


from dataclasses import dataclass
from bisect import bisect_left, bisect_right
import re
from typing import Iterable, Sequence

import tiktoken

from app.models.manual_page import ManualPage


# Bloques separados por líneas en blanco: párrafos.
PARAGRAPH_RE = re.compile(r"\S[\s\S]*?(?=(?:\n\s*\n)+|\Z)", re.UNICODE)

# Segmentación simple por oraciones/líneas para bloques demasiado grandes.
SENTENCE_RE = re.compile(
    r"[^.!?;\n]+(?:[.!?;]+(?=\s|$)|$)|[^\n]+(?:\n|$)",
    re.UNICODE,
)


@dataclass(slots=True)
class ChunkingConfig:
    """
    Configuración para el servicio de chunking, con valores por defecto.

    Attributes:
        min_tokens: número mínimo de tokens que debería tener un chunk, para evitar chunks muy pequeños.
        target_tokens: número objetivo de tokens por chunk, para guiar la construcción de los chunks.
        max_tokens: número máximo de tokens que un chunk puede tener, forzando divisiones si es necesario.
        overlap_tokens: número de tokens de solapamiento entre chunks consecutivos de la misma página, para mejorar la coherencia en la recuperación.
        model_name: nombre del modelo para escoger el tokenizador real. Si no existe mapping en tiktoken, se usa cl100k_base como fallback.

    """
    min_tokens: int = 90
    target_tokens: int = 120
    max_tokens: int = 250
    overlap_tokens: int = 30
    model_name: str = "cl100k_base"


@dataclass(slots=True)
class ChunkDTO:
    """
    DTO interno de chunk generado a partir de una página.

    Attributes:
        manual_id: Identificador del manual al que pertenece el chunk.
        page_id: Identificador de la página de origen del chunk.
        page_number: Número de página de origen del chunk.
        chunk_index: Índice del chunk dentro de la página (0-based).
        text: Texto original del chunk.
        start_offset: Offset absoluto en caracteres desde el inicio de la página donde comienza el chunk.
        end_offset: Offset absoluto en caracteres desde el inicio de la página donde termina el chunk.
        char_count: Número de caracteres en el chunk.
        token_count: Número de tokens en el chunk.
    """
    manual_id: int
    page_id: int
    page_number: int
    chunk_index: int
    text: str
    start_offset: int
    end_offset: int
    char_count: int
    token_count: int


class ChunkerService:
    """
    Servicio responsable de dividir ManualPage.clean_text en chunks trazables. Los principios de este servicio
    son:
        - usa clean_text como entrada
        - no mezcla páginas
        - intenta respetar párrafos/bloques
        - si un bloque es demasiado grande, lo divide por oraciones
        - si aún así es demasiado grande, cae a división por ventanas de tokens
        - aplica overlap entre chunks consecutivos de la misma página
    """

    def __init__(self, config: ChunkingConfig | None = None) -> None:
        self.config = config or ChunkingConfig()
        self.encoding = self._build_encoding(self.config.model_name)

    @staticmethod
    def _build_encoding(model_name: str) -> tiktoken.Encoding:
        try:
            return tiktoken.encoding_for_model(model_name)
        except KeyError:
            # Fallback genérico si el modelo no tiene un encoding específico en tiktoken.
            return tiktoken.get_encoding("cl100k_base")

    def chunk_page(self, page: ManualPage) -> list[ChunkDTO]:
        """
        Chunking de una sola página.

        Args:
            page: ManualPage a chunkear.

        Returns:
            list[ChunkDTO]: Lista de chunks generados a partir de la página, con metadatos completos para trazabilidad.
        """
        text = page.clean_text or ""
        if not text.strip():
            return []

        # Paso 1: extraer bloques semánticos básicos (párrafos).
        block_spans = self._extract_block_spans(text)
        # Paso 2: dividir bloques demasiado grandes por oraciones/líneas.
        block_spans = self._split_oversized_blocks(text, block_spans)
        # Paso 3: construir los spans de los chunks finales.
        chunk_spans = self._build_chunk_spans(text, block_spans)

        chunks: list[ChunkDTO] = []
        for chunk_index, (start, end) in enumerate(chunk_spans):
            chunk_text = text[start:end]
            chunks.append(
                ChunkDTO(
                    manual_id=page.manual_id,
                    page_id=page.id,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                    text=chunk_text,
                    start_offset=start,
                    end_offset=end,
                    char_count=len(chunk_text),
                    token_count=self._count_tokens(chunk_text),
                )
            )

        return chunks

    def chunk_pages(self, pages: Sequence[ManualPage]) -> list[ChunkDTO]:
        """
        Chunking de varias páginas, manteniendo el aislamiento por página.

        Args:
            pages: Secuencia de ManualPage a chunkear.

        Returns:
            list[ChunkDTO]: Lista de chunks generados a partir de las páginas, con met
        """
        all_chunks: list[ChunkDTO] = []

        for page in sorted(pages, key=lambda p: p.page_number):
            all_chunks.extend(self.chunk_page(page))

        return all_chunks

    def _extract_block_spans(self, text: str) -> list[tuple[int, int]]:
        """
        Extrae bloques semánticos básicos, normalmente párrafos.

        Args:
            text: Texto limpio de la página.

        Returns:
            list[tuple[int, int]]: Lista de spans (start, end) que delimitan bloques semánticos.
        """
        # Solo consideramos bloques con contenido real (no solo espacios).
        spans = [
            (match.start(), match.end())
            for match in PARAGRAPH_RE.finditer(text)
            if text[match.start():match.end()].strip()
        ]

        if spans:
            return spans

        # Fallback: si no detecta párrafos, usar toda la página.
        return [(0, len(text))]

    def _split_oversized_blocks(
        self,
        text: str,
        block_spans: Iterable[tuple[int, int]],
    ) -> list[tuple[int, int]]:
        """
        Divide bloques demasiado grandes antes de construir los chunks finales.

        Args:
            text: Texto limpio de la página.
            block_spans: Spans de bloques extraídos inicialmente.

        Returns:
            list[tuple[int, int]]: Lista de spans de bloques, donde los bloques grandes han sido divididos por oraciones.
        """
        output: list[tuple[int, int]] = []

        for start, end in block_spans:
            if self._count_tokens(text[start:end]) <= self.config.max_tokens:
                output.append((start, end))
                continue

            # El bloque es demasiado grande, intentar dividirlo por oraciones/líneas.
            output.extend(self._split_large_block(text, start, end))

        return output

    def _split_large_block(self, text: str, start: int, end: int) -> list[tuple[int, int]]:
        """
        Intenta dividir primero por oraciones/líneas. Si no basta, divide por ventanas de tokens.

        Args:
            text: Texto limpio de la página.
            start: Offset de inicio del bloque a dividir.
            end: Offset de fin del bloque a dividir.

        Returns:
            list[tuple[int, int]]: Lista de spans resultantes de dividir el bloque.
        """
        block_text = text[start:end]

        # Extraemos spans de oraciones/líneas dentro del bloque.
        sentence_spans = [
            (start + match.start(), start + match.end())
            for match in SENTENCE_RE.finditer(block_text)
            if block_text[match.start():match.end()].strip()
        ]

        # Si realmente no hay estructura utilizable, ir a ventanas por tokens.
        if len(sentence_spans) <= 1:
            return self._split_span_by_token_windows(text, start, end, self.config.max_tokens)

        merged: list[tuple[int, int]] = []
        # Empezamos con el primer span de oración
        current_start, current_end = sentence_spans[0]

        # Bucle para intentar ir extendiendo el bloque actual con oraciones siguientes, hasta que se supere max_tokens.
        for sent_start, sent_end in sentence_spans[1:]:
            proposed_text = text[current_start:sent_end]
            if self._count_tokens(proposed_text) <= self.config.max_tokens:
                current_end = sent_end
            else:
                merged.append((current_start, current_end))
                current_start, current_end = sent_start, sent_end

        merged.append((current_start, current_end))

        final_spans: list[tuple[int, int]] = []

        # Ahora tenemos bloques extendidos por oraciones, pero algunos pueden seguir siendo demasiado grandes, así que aplicamos ventanas de tokens si es necesario.
        for span_start, span_end in merged:
            if self._count_tokens(text[span_start:span_end]) <= self.config.max_tokens:
                final_spans.append((span_start, span_end))
            else:
                # Aplicamos división por ventanas de tokens ya que la división por oraciones no fue suficiente.
                final_spans.extend(
                    self._split_span_by_token_windows(
                        text,
                        span_start,
                        span_end,
                        self.config.max_tokens,
                    )
                )

        return final_spans

    def _split_span_by_token_windows(
        self,
        text: str,
        start: int,
        end: int,
        max_tokens: int,
    ) -> list[tuple[int, int]]:
        """
        Fallback duro: partir por ventanas de tokens cuando el bloque/oración es demasiado grande.

        Args:
            text: Texto limpio de la página.
            start: Offset de inicio del span a dividir.
            end: Offset de fin del span a dividir.
            max_tokens: Número máximo de tokens por ventana.

        Returns:
            list[tuple[int, int]]: Lista de spans resultantes de dividir el bloque por ventanas de tokens.
        """
        # Obtenemos los spans de tokens para el bloque completo.
        token_spans = self._token_spans(text[start:end], base_offset=start)

        if not token_spans:
            return []

        if len(token_spans) <= max_tokens:
            return [(start, end)]

        windows: list[tuple[int, int]] = []
        idx = 0

        while idx < len(token_spans):
            window_start = token_spans[idx][0]
            # Calculamos el índice del último token que cabe en la ventana.
            last_idx = min(idx + max_tokens - 1, len(token_spans) - 1)

            if last_idx + 1 < len(token_spans):
                window_end = token_spans[last_idx + 1][0]
            else:
                window_end = end

            windows.append((window_start, window_end))
            idx = last_idx + 1

        return windows

    def _build_chunk_spans(
        self,
        text: str,
        block_spans: Sequence[tuple[int, int]],
    ) -> list[tuple[int, int]]:
        """
        Construye los chunks finales a partir de los bloques ya preparados.

        Args:
            text: Texto limpio de la página.
            block_spans: Spans de bloques ya divididos por párrafos/oraciones/tokens.

        Returns:
            list[tuple[int, int]]: Lista de spans (start, end) que delimitan los chunks finales, con overlap aplicado.
        """
        if not block_spans:
            return []

        chunk_spans: list[tuple[int, int]] = []

        current_start, current_end = block_spans[0]

        for block_start, block_end in block_spans[1:]:
            current_tokens = self._count_tokens(text[current_start:current_end])
            proposed_tokens = self._count_tokens(text[current_start:block_end])

            should_extend = False

            if proposed_tokens <= self.config.target_tokens:
                should_extend = True
            elif proposed_tokens <= self.config.max_tokens and current_tokens < self.config.min_tokens:
                should_extend = True

            if should_extend:
                current_end = block_end
                continue

            # Cerramos chunk actual.
            chunk_spans.append((current_start, current_end))

            # Preparamos el nuevo chunk con overlap si cabe.
            overlap_start = self._compute_overlap_start(text, current_start, current_end)
            next_start = block_start

            # Si el overlap cabe dentro del bloque actual y no hace que el chunk supere max_tokens, lo aplicamos.
            if overlap_start is not None:
                candidate_tokens = self._count_tokens(text[overlap_start:block_end])
                if candidate_tokens <= self.config.max_tokens:
                    next_start = overlap_start

            current_start, current_end = next_start, block_end

        chunk_spans.append((current_start, current_end))
        return chunk_spans

    def _compute_overlap_start(
        self,
        text: str,
        start: int,
        end: int,
    ) -> int | None:
        """
        Devuelve el offset absoluto desde el que debe comenzar el overlap del siguiente chunk.

        Args:
            text: Texto limpio de la página.
            start: Offset de inicio del chunk actual.
            end: Offset de fin del chunk actual.
        """
        token_spans = self._token_spans(text[start:end], base_offset=start)

        if not token_spans:
            return None

        if len(token_spans) <= self.config.overlap_tokens:
            return start

        # El offset de inicio del overlap será el start del token que está a `overlap_tokens` del final del chunk actual.
        return token_spans[-self.config.overlap_tokens][0]

    def _count_tokens(self, text: str) -> int:
        return len(self.encoding.encode(text))

    def _token_spans(self, text: str, base_offset: int = 0) -> list[tuple[int, int]]:
        """
        Devuelve spans absolutos (start, end) de cada token REAL sobre el texto original. 
        La estrategia es:
        - codificamos el texto completo
        - para cada token, obtenemos sus bytes
        - reconstruimos los offsets sobre los bytes UTF-8 del texto
        - convertimos esos offsets de bytes a offsets de caracteres

        Esto permite seguir trabajando con slicing de strings en Python.

        Args:
            text: Texto limpio de la página.
            base_offset: Offset base para los spans resultantes.
        
        Returns:
            list[tuple[int, int]]: Lista de spans (start, end) para cada token, con offsets absolutos.

        Raises:
            ValueError: Si no se pueden reconstruir los offsets de token correctamente.
        """
        # Codificamos el texto completo para obtener los IDs de tokens.
        token_ids = self.encoding.encode(text)
        if not token_ids:
            return []

        text_bytes = text.encode("utf-8")

        # Guardamos los offsets de inicio de cada caracter más el offset final.
        # Los tokens de tiktoken pueden empezar o terminar en mitad de una secuencia
        # UTF-8, así que no podemos asumir que todo byte_offset coincidirá con una
        # frontera exacta de caracter.
        byte_boundaries: list[int] = []
        byte_pos = 0
        for ch in text:
            byte_boundaries.append(byte_pos)
            byte_pos += len(ch.encode("utf-8"))
        byte_boundaries.append(byte_pos)  # offset final

        spans: list[tuple[int, int]] = []
        cursor = 0

        for token_id in token_ids:
            # Obtenemos los bytes del token actual.
            token_bytes = self.encoding.decode_single_token_bytes(token_id)
            token_len = len(token_bytes)

            start_byte = cursor
            end_byte = cursor + token_len

            # Seguridad básica: en teoría debe encajar exactamente.
            if text_bytes[start_byte:end_byte] != token_bytes:
                raise ValueError(
                    "No se pudieron reconstruir los offsets de token correctamente."
                )

            # Para el inicio usamos la frontera de caracter anterior o exacta.
            start_char = max(0, bisect_right(byte_boundaries, start_byte) - 1)
            # Para el final usamos la siguiente frontera de caracter o exacta,
            # evitando cortar un caracter Unicode por la mitad.
            end_char = bisect_left(byte_boundaries, end_byte)
            spans.append((base_offset + start_char, base_offset + end_char))

            cursor = end_byte

        return spans
