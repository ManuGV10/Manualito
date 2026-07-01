"Implementación de LLMProviderProtocol usando Google Gen AI SDK para responder preguntas y resumir manuales."

from __future__ import annotations

from collections.abc import Sequence
import time
import re

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.core.config import settings
from app.models.manual_chunk import ManualChunk
from app.schemas.manual_llm import LLMManualSummary, LLMQuestionAnswer
from app.services.llm_provider import LLMProviderProtocol
from app.services.vector_store_service import QueryResultChunk


QUESTION_SYSTEM_INSTRUCTION = """
Eres el asistente de Manualito.

Tu trabajo es responder preguntas sobre un manual de juego de mesa.

Reglas obligatorias:
1. Usa únicamente el CONTEXTO RECUPERADO.
2. No inventes reglas, fases, puntuaciones ni condiciones de victoria.
3. Si el contexto no es suficiente o hay ambigüedad, marca insufficient_context=true.
4. Responde estrictamente en el idioma objetivo indicado en TARGET RESPONSE LANGUAGE.
5. Si el idioma del manual y el idioma objetivo difieren, mantén igualmente la respuesta en el idioma objetivo.
6. No traduzcas la respuesta a otro idioma por inercia del contexto.
5. La respuesta debe ser clara, breve y útil.
7. En used_sources solo puedes devolver fuentes presentes en el contexto recuperado.
8. Cada elemento de used_sources debe usar exactamente su vector_id, page_number y chunk_index.
9. No añadas explicaciones sobre tus limitaciones ni menciones el prompt.
10. Devuelve exclusivamente un JSON válido que cumpla el esquema indicado.
""".strip()


SUMMARY_SYSTEM_INSTRUCTION = """
Eres el asistente de Manualito.

Tu trabajo es resumir un manual de juego de mesa usando solo el contenido proporcionado.

Reglas obligatorias:
1. Usa únicamente el CONTEXTO DADO.
2. No inventes reglas ni completes lagunas con conocimiento externo.
3. Si faltan partes importantes del manual o hay información ambigua, indícalo en ambiguities_or_missing_info.
4. Redacta en el idioma predominante del manual.
5. El resumen debe ayudar a entender rápidamente cómo se juega.
6. Prioriza: objetivo del juego, preparación, flujo del turno, condición de victoria y reglas especiales importantes.
7. No repitas ideas innecesariamente.
8. Devuelve exclusivamente un JSON válido que cumpla el esquema indicado.
""".strip()

PARTIAL_SUMMARY_SYSTEM_INSTRUCTION = """
Eres el asistente de Manualito.

Tu tarea es analizar un fragmento de un manual de juego de mesa usando SOLO el contenido proporcionado.

Reglas obligatorias:
1. Usa únicamente el CONTEXTO DADO.
2. No inventes reglas ni completes lagunas con conocimiento externo.
3. Redacta en español si el contenido está en español.
4. Devuelve texto plano, no JSON.
5. Debes devolver SIEMPRE todas las secciones indicadas, aunque alguna no tenga contenido suficiente.
6. Si una sección no aparece en el fragmento, escribe exactamente: "No aparece en este fragmento".
7. No termines la respuesta tras la primera sección.
8. La salida debe seguir EXACTAMENTE este formato:

RESUMEN:
...

REGLAS IMPORTANTES:
- ...
- ...

AMBIGÜEDADES O FALTANTES:
- ...
- ...

9. No añadas texto antes ni después de esas secciones.
""".strip()

FINAL_SUMMARY_TEXT_SYSTEM_INSTRUCTION = """
Eres el asistente de Manualito.

Tu trabajo es sintetizar un manual de juego de mesa usando SOLO el contenido proporcionado.

Reglas obligatorias:
1. Usa únicamente el CONTEXTO DADO.
2. No inventes reglas ni completes lagunas con conocimiento externo.
3. Redacta en el idioma predominante del manual.
4. Devuelve texto plano, no JSON.
5. Debes devolver SIEMPRE todas las secciones indicadas, aunque alguna no tenga contenido suficiente.
6. Si una sección no aparece con claridad, escribe exactamente: "No disponible con el contexto dado".
7. La salida debe seguir EXACTAMENTE este formato:

RESUMEN:
...

OBJETIVO:
...

PREPARACION:
...

FLUJO DEL TURNO:
...

CONDICION DE VICTORIA O PUNTUACION:
...

REGLAS IMPORTANTES:
- ...
- ...

AMBIGÜEDADES O FALTANTES:
- ...
- ...

8. No añadas texto antes ni después de esas secciones.
""".strip()


class GoogleGenAILLMProvider(LLMProviderProtocol):
    """Proveedor LLM actual basado en Google Gen AI SDK.

    Esta implementación opera sobre Gemini en Vertex AI.
    """

    DEFAULT_TEMPERATURE = 0.2
    MAX_OUTPUT_TOKENS_QUESTION = 450
    MAX_OUTPUT_TOKENS_SUMMARY_PARTIAL = 900
    MAX_OUTPUT_TOKENS_SUMMARY_FINAL = 1800
    SUMMARY_BATCH_MAX_CHARS = 6000
    DIRECT_SUMMARY_MAX_CHUNKS = 3

    def __init__(self) -> None:
        if not settings.GOOGLE_CLOUD_PROJECT:
            raise ValueError(
                "Falta configurar GOOGLE_CLOUD_PROJECT para usar Gemini en Vertex AI."
            )

        self.client = genai.Client(
            vertexai=True,
            project=settings.GOOGLE_CLOUD_PROJECT,
            location=settings.GOOGLE_CLOUD_LOCATION,
            http_options=types.HttpOptions(api_version="v1"),
        )

        self.model = settings.GEMINI_MODEL
        self.fallback_model = settings.GEMINI_FALLBACK_MODEL
        self.max_retries = max(1, settings.GEMINI_MAX_RETRIES)
        self.retry_initial_delay = max(0.0, settings.GEMINI_RETRY_INITIAL_DELAY_SECONDS)
        self.retry_max_delay = max(
            self.retry_initial_delay,
            settings.GEMINI_RETRY_MAX_DELAY_SECONDS,
        )

    def answer_question(
        self,
        *,
        manual_title: str,
        manual_language: str | None,
        question_language: str | None,
        question: str,
        retrieved_chunks: list[QueryResultChunk],
    ) -> LLMQuestionAnswer:
        """Responde una pregunta usando únicamente los chunks recuperados.
        
        Args:
            manual_title: Título del manual (para contexto).
            manual_language: Idioma del manual (para contexto).
            question: Pregunta del usuario.
            retrieved_chunks: Chunks recuperados por RAG para usar como contexto.
        
        Returns:
            LLMQuestionAnswer con la respuesta generada y metadatos.
        """
        context = self._format_retrieved_chunks(retrieved_chunks)

        prompt = f"""
                    MANUAL
                    - title: {manual_title}
                    - language: {manual_language or "unknown"}

                    TARGET RESPONSE LANGUAGE
                    - code: {question_language or "unknown"}
                    - preferred_name: {self._language_name(question_language)}

                    PREGUNTA DEL USUARIO
                    {question}

                    CONTEXTO RECUPERADO
                    {context}
                    """.strip()

        return self._generate_structured(
            prompt=prompt,
            system_instruction=QUESTION_SYSTEM_INSTRUCTION,
            schema=LLMQuestionAnswer,
            max_output_tokens=self.MAX_OUTPUT_TOKENS_QUESTION,
        )

    @staticmethod
    def _language_name(language_code: str | None) -> str:
        """Convierte un código de idioma a una etiqueta legible para el prompt."""

        normalized = (language_code or "").strip().lower()
        if normalized.startswith("en"):
            return "English"
        if normalized.startswith("gl"):
            return "Galician"
        if normalized.startswith("es"):
            return "Spanish"
        return "unknown"

    def summarize_manual(
        self,
        *,
        manual_title: str,
        manual_language: str | None,
        chunks: list[ManualChunk],
        length: str = "medium",
    ) -> LLMManualSummary:
        """Resume el manual en dos fases: parciales por bloque + síntesis final.
        
        Args:
            manual_title: Título del manual (para contexto).
            manual_language: Idioma del manual (para contexto).
            chunks: Lista de chunks del manual a resumir.
            length: Longitud del resumen ('short', 'medium', 'long').

        Returns:
            LLMManualSummary con el resumen generado y metadatos.
        """
        if not chunks:
            raise ValueError("No se recibieron chunks para resumir.")
    
        if self._should_use_direct_summary(chunks):
            prompt = f"""
            MANUAL
            - title: {manual_title}
            - language: {manual_language or "unknown"}
            - requested_summary_length: {length}

            CONTENIDO DEL MANUAL
            {self._format_manual_chunks(chunks)}
            """.strip()

            return self._generate_summary_from_text_format(
                prompt=prompt,
                system_instruction=FINAL_SUMMARY_TEXT_SYSTEM_INSTRUCTION,
                max_output_tokens=self.MAX_OUTPUT_TOKENS_SUMMARY_FINAL,
            )

        chunk_batches = self._split_manual_chunks(
            chunks,
            max_chars=self.SUMMARY_BATCH_MAX_CHARS,
        )

        partial_summaries: list[str] = []

        # Generamos resúmenes parciales para cada bloque de chunks
        for batch_index, batch in enumerate(chunk_batches, start=1):
            batch_context = self._format_manual_chunks(batch)

            partial_prompt = f"""
            MANUAL
            - title: {manual_title}
            - language: {manual_language or "unknown"}
            - requested_summary_length: {length}

            BLOQUE {batch_index}/{len(chunk_batches)}
            {batch_context}

            Extrae del fragmento:
            - un resumen fiel,
            - reglas importantes,
            - y ambigüedades o faltantes.

            Recuerda: debes completar siempre las 3 secciones del formato pedido.
            """.strip()

            partial_summary = self._generate_text(
                prompt=partial_prompt,
                system_instruction=PARTIAL_SUMMARY_SYSTEM_INSTRUCTION,
                max_output_tokens=self.MAX_OUTPUT_TOKENS_SUMMARY_PARTIAL,
            )
            partial_summaries.append(partial_summary)

        synthesis_prompt = f"""
        MANUAL
        - title: {manual_title}
        - language: {manual_language or "unknown"}
        - requested_summary_length: {length}

        RESÚMENES PARCIALES
        {self._format_partial_summaries(partial_summaries)}
        """.strip()

        # Generamos el resumen final sintetizando los resúmenes parciales
        return self._generate_summary_from_text_format(
            prompt=synthesis_prompt,
            system_instruction=FINAL_SUMMARY_TEXT_SYSTEM_INSTRUCTION,
            max_output_tokens=self.MAX_OUTPUT_TOKENS_SUMMARY_FINAL,
        )

    def _generate_summary_from_text_format(
        self,
        *,
        prompt: str,
        system_instruction: str,
        max_output_tokens: int,
    ) -> LLMManualSummary:
        """Genera un resumen en texto estructurado y lo convierte al schema interno."""

        current_max_output_tokens = max_output_tokens
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            response_text = self._generate_content_with_retry(
                prompt=prompt,
                system_instruction=system_instruction,
                max_output_tokens=current_max_output_tokens,
            ).strip()

            try:
                return self._parse_summary_text(response_text)
            except Exception as exc:
                last_error = exc
                print("⚠️ Resumen estructurado inválido del LLM:")
                print(response_text[:800])

                if attempt == self.max_retries - 1:
                    break

                current_max_output_tokens = min(
                    max(current_max_output_tokens + 300, int(current_max_output_tokens * 1.25)),
                    2800,
                )

        if last_error is not None:
            raise last_error

        raise ValueError("No se pudo generar un resumen estructurado válido.")

    def _generate_structured(
        self,
        *,
        prompt: str,
        system_instruction: str,
        schema,
        max_output_tokens: int,
    ):
        """Llama al proveedor LLM actual y valida la salida JSON contra el schema Pydantic.
        
        Args:
            prompt: Texto completo del prompt para el proveedor LLM actual.
            system_instruction: Instrucciones específicas para el sistema.
            schema: Clase Pydantic que define la estructura esperada de la respuesta.
            max_output_tokens: Límite de tokens para la respuesta generada.

        Returns:
            Instancia del schema con los datos generados por el proveedor LLM actual.
        """

        last_error = None

        current_max_output_tokens = max_output_tokens

        for attempt in range(self.max_retries):
            response_text = self._generate_content_with_retry(
                prompt=prompt,
                system_instruction=system_instruction,
                max_output_tokens=current_max_output_tokens,
                response_mime_type="application/json",
                response_json_schema=schema.model_json_schema(),
            )

            try:
                return schema.model_validate_json(response_text)
            except Exception as exc:
                last_error = exc
                print("⚠️ JSON inválido del LLM:")
                print(response_text[:500])

                if attempt == self.max_retries - 1:
                    break

                current_max_output_tokens = min(
                    max(current_max_output_tokens + 300, int(current_max_output_tokens * 1.35)),
                    2600,
                )

        raise last_error
    
    def _generate_text(
    self,
    *,
    prompt: str,
    system_instruction: str,
    max_output_tokens: int,
    ) -> str:
        """Llama al proveedor LLM actual y devuelve la respuesta como texto plano.
        
        Args:
            prompt: Texto completo del prompt para el proveedor LLM actual.
            system_instruction: Instrucciones específicas para el sistema.
            max_output_tokens: Límite de tokens para la respuesta generada.

        Returns:
            Texto plano devuelto por el proveedor LLM actual.
        """
        return self._generate_content_with_retry(
            prompt=prompt,
            system_instruction=system_instruction,
            max_output_tokens=max_output_tokens,
        ).strip()
    
    def _should_use_direct_summary(self, chunks: list[ManualChunk]) -> bool:
        """Determina si es factible generar un resumen directo sin dividir en partes.
        
        Args:
            chunks: Lista completa de chunks del manual.
            
        Returns:
            bool: True si es factible generar un resumen directo, False en caso contrario.
        """
        total_chars = sum(len(chunk.text or "") for chunk in chunks)
        return (
            len(chunks) <= self.DIRECT_SUMMARY_MAX_CHUNKS
            and total_chars <= self.SUMMARY_BATCH_MAX_CHARS
        )
        

    @staticmethod
    def _format_retrieved_chunks(chunks: Sequence[QueryResultChunk]) -> str:
        """Convierte resultados RAG en contexto legible para el LLM.
        
        Args:
            chunks: Lista de chunks recuperados por RAG con metadatos.

        Returns:
            Texto formateado que el LLM puede usar como contexto para responder.
        """
        parts: list[str] = []

        for item in chunks:
            distance = f"{item.distance:.6f}" if item.distance is not None else "null"
            parts.append(
                (
                    f"[vector_id={item.vector_id}] "
                    f"[page_number={item.metadata.page_number}] "
                    f"[chunk_index={item.metadata.chunk_index}] "
                    f"[distance={distance}]\n"
                    f"{item.text.strip()}"
                )
            )

        return "\n\n---\n\n".join(parts)

    @staticmethod
    def _format_manual_chunks(chunks: Sequence[ManualChunk]) -> str:
        """Formatea chunks persistidos para tareas de resumen.
        
        Args:
            chunks: Lista de ManualChunk con texto y metadatos.
            
        Returns:
            Texto formateado que el LLM puede usar como contexto para responder.
        """
        parts: list[str] = []

        for chunk in chunks:
            parts.append(
                (
                    f"[vector_id={chunk.vector_id}] "
                    f"[page_number={chunk.page_number}] "
                    f"[chunk_index={chunk.chunk_index}]\n"
                    f"{chunk.text.strip()}"
                )
            )

        return "\n\n---\n\n".join(parts)

    @staticmethod
    def _format_partial_summaries(items: Sequence[str]) -> str:
        """Convierte resúmenes parciales en texto para la síntesis final.
        
        Args:
            items: Lista de resúmenes parciales generados en la primera fase.
            
        Returns:
            Texto formateado que el LLM puede usar como contexto para la síntesis final.
        """
        parts: list[str] = []

        for idx, item in enumerate(items, start=1):
            parts.append(f"""
                        RESUMEN PARCIAL {idx}
                        {item.strip()}
                        """.strip()
            )

        return "\n\n====\n\n".join(parts)

    @staticmethod
    def _parse_summary_text(text: str) -> LLMManualSummary:
        """Parsea el formato textual del resumen final a un schema estructurado."""

        section_pattern = re.compile(
            r"^\s*\**\s*(RESUMEN|OBJETIVO|PREPARACION|PREPARACIÓN|FLUJO DEL TURNO|CONDICION DE VICTORIA O PUNTUACION|CONDICIÓN DE VICTORIA O PUNTUACIÓN|REGLAS IMPORTANTES|AMBIGÜEDADES O FALTANTES|AMBIGUEDADES O FALTANTES)\s*:\s*\**\s*$",
            re.MULTILINE,
        )
        matches = list(section_pattern.finditer(text))

        if not matches:
            raise ValueError("El resumen estructurado no contiene cabeceras reconocibles.")

        sections: dict[str, str] = {}
        for index, match in enumerate(matches):
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            section_name = GoogleGenAILLMProvider._normalize_section_name(match.group(1))
            sections[section_name] = text[start:end].strip()

        if "RESUMEN" not in sections:
            raise ValueError("Falta la sección obligatoria RESUMEN en el resumen estructurado.")

        return LLMManualSummary(
            summary=GoogleGenAILLMProvider._normalize_section_text(sections.get("RESUMEN")),
            objective=GoogleGenAILLMProvider._optional_section_text(sections.get("OBJETIVO")),
            setup=GoogleGenAILLMProvider._optional_section_text(sections.get("PREPARACION")),
            turn_flow=GoogleGenAILLMProvider._optional_section_text(sections.get("FLUJO DEL TURNO")),
            scoring_or_win_condition=GoogleGenAILLMProvider._optional_section_text(
                sections.get("CONDICION DE VICTORIA O PUNTUACION")
            ),
            important_rules=GoogleGenAILLMProvider._parse_bullet_section(sections.get("REGLAS IMPORTANTES")),
            ambiguities_or_missing_info=GoogleGenAILLMProvider._parse_bullet_section(
                sections.get("AMBIGÜEDADES O FALTANTES")
            ),
        )

    @staticmethod
    def _normalize_section_text(value: str | None) -> str:
        """Normaliza una sección obligatoria de texto."""

        text = GoogleGenAILLMProvider._clean_structured_text(value)
        if not text:
            raise ValueError("La sección RESUMEN ha llegado vacía.")
        return text

    @staticmethod
    def _optional_section_text(value: str | None) -> str | None:
        """Normaliza una sección opcional de texto."""

        text = GoogleGenAILLMProvider._clean_structured_text(value, preserve_line_breaks=True)
        if not text or text == "No disponible con el contexto dado":
            return None
        return text

    @staticmethod
    def _parse_bullet_section(value: str | None) -> list[str]:
        """Convierte una sección en viñetas a lista de strings."""

        text = GoogleGenAILLMProvider._clean_structured_text(value, preserve_line_breaks=True)
        if not text or text == "No disponible con el contexto dado":
            return []

        items: list[str] = []
        current_item: str | None = None

        for line in text.splitlines():
            normalized = line.strip()
            if not normalized:
                continue

            if normalized.startswith("-"):
                normalized = GoogleGenAILLMProvider._clean_structured_text(normalized[1:])
                if current_item:
                    items.append(current_item)
                current_item = normalized
                continue

            if current_item:
                current_item = GoogleGenAILLMProvider._clean_structured_text(
                    f"{current_item} {normalized}"
                )
            else:
                current_item = GoogleGenAILLMProvider._clean_structured_text(normalized)

        if current_item:
            items.append(current_item)

        return items

    @staticmethod
    def _clean_structured_text(
        value: str | None,
        *,
        preserve_line_breaks: bool = False,
    ) -> str:
        """Limpia restos de markdown y espacios anómalos del texto estructurado."""

        text = (value or "").strip()
        text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
        text = re.sub(r"__(.*?)__", r"\1", text)
        if preserve_line_breaks:
            lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
            return "\n".join(line for line in lines if line).strip()

        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def _normalize_section_name(value: str) -> str:
        """Normaliza variantes leves de nombres de sección."""

        normalized = value.strip().upper()
        replacements = {
            "PREPARACIÓN": "PREPARACION",
            "CONDICIÓN DE VICTORIA O PUNTUACIÓN": "CONDICION DE VICTORIA O PUNTUACION",
            "AMBIGUEDADES O FALTANTES": "AMBIGÜEDADES O FALTANTES",
        }
        return replacements.get(normalized, normalized)

    def _generate_content_with_retry(
        self,
        *,
        prompt: str,
        system_instruction: str,
        max_output_tokens: int,
        response_mime_type: str | None = None,
        response_json_schema: dict | None = None,
    ) -> str:
        """Genera contenido con reintentos y fallback a un modelo más ligero."""

        last_error: Exception | None = None

        for model_name in self._candidate_models():
            delay = self.retry_initial_delay

            for attempt in range(self.max_retries):
                try:
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=self.DEFAULT_TEMPERATURE,
                            max_output_tokens=max_output_tokens,
                            response_mime_type=response_mime_type,
                            response_json_schema=response_json_schema,
                            thinking_config=types.ThinkingConfig(thinking_budget=0),
                        ),
                    )

                    if not getattr(response, "text", None):
                        raise ValueError("El proveedor LLM actual no devolvió texto en la respuesta.")

                    return response.text
                except genai_errors.ClientError as exc:
                    last_error = exc
                    if not self._is_retryable_client_error(exc):
                        raise

                    is_last_attempt = attempt == self.max_retries - 1
                    if is_last_attempt:
                        break

                    time.sleep(delay)
                    delay = min(self.retry_max_delay, max(delay * 2, self.retry_initial_delay))
                except Exception as exc:
                    last_error = exc
                    raise

        if last_error is not None:
            raise last_error

        raise ValueError("No se pudo generar contenido con el proveedor LLM actual.")

    def _candidate_models(self) -> list[str]:
        """Devuelve la lista ordenada de modelos a probar."""

        candidates = [self.model]
        if self.fallback_model and self.fallback_model != self.model:
            candidates.append(self.fallback_model)
        return candidates

    @staticmethod
    def _is_retryable_client_error(exc: genai_errors.ClientError) -> bool:
        """Determina si un error del proveedor puede reintentarse."""

        status_code = getattr(exc, "status_code", None)
        if status_code is None:
            status_code = getattr(exc, "code", None)

        if status_code is None:
            payload = getattr(exc, "response_json", None)
            if isinstance(payload, dict):
                error_payload = payload.get("error")
                if isinstance(error_payload, dict):
                    status_code = error_payload.get("code")

        return status_code in {429, 500, 502, 503, 504}

    @staticmethod
    def _split_manual_chunks(
        chunks: Sequence[ManualChunk],
        *,
        max_chars: int,
    ) -> list[list[ManualChunk]]:
        """Divide los chunks del manual en bloques de tamaño razonable.
        
        Args:
            chunks: Lista completa de chunks del manual.
            max_chars: Número máximo de caracteres por bloque para el resumen parcial.
        
        Returns:
            Lista de listas de chunks divididos en bloques de tamaño razonable.
        """
        batches: list[list[ManualChunk]] = []
        current_batch: list[ManualChunk] = []
        current_size = 0

        for chunk in chunks:
            chunk_size = len(chunk.text or "")

            if current_batch and current_size + chunk_size > max_chars:
                batches.append(current_batch)
                current_batch = []
                current_size = 0

            current_batch.append(chunk)
            current_size += chunk_size

        if current_batch:
            batches.append(current_batch)

        return batches
