from __future__ import annotations

import json
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.logging import get_logger


logger = get_logger(__name__)


class LLMService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider = self.settings.llm_provider.lower()
        self.model = self.settings.llm_model
        self._client = None

        if self.provider == "openai":
            if not self.settings.openai_api_key:
                self._fallback_to_mock_or_raise(
                    "OPENAI_API_KEY is required when LLM_PROVIDER=openai."
                )
            from openai import OpenAI

            self._client = OpenAI(api_key=self.settings.openai_api_key)
        elif self.provider == "gemini":
            if not self.settings.gemini_api_key:
                self._fallback_to_mock_or_raise(
                    "GEMINI_API_KEY is required when LLM_PROVIDER=gemini."
                )
            self._client = httpx.Client(
                base_url=self.settings.gemini_base_url.rstrip("/"),
                timeout=120.0,
                headers={
                    "x-goog-api-key": self.settings.gemini_api_key,
                    "Content-Type": "application/json",
                },
            )
        elif self.provider == "ollama":
            self._client = httpx.Client(
                base_url=self.settings.ollama_base_url.rstrip("/"),
                timeout=120.0,
            )
        elif self.provider != "mock":
            self._fallback_to_mock_or_raise(
                f"Unsupported LLM provider configured: {self.provider}."
            )

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if self.provider == "mock":
            return self._mock_text_response(user_prompt)
        if self.provider == "openai":
            response = self._client.responses.create(
                model=self.model,
                instructions=system_prompt,
                input=user_prompt,
                temperature=0.4,
            )
            return self._extract_output_text(response)
        if self.provider == "gemini":
            payload = self._gemini_generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.4,
            )
            return self._extract_gemini_text(payload)
        if self.provider == "ollama":
            payload = self._ollama_generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.4,
            )
            return self._extract_ollama_text(payload)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unsupported LLM provider: {self.provider}",
        )

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        schema_name: str,
        schema: dict[str, Any],
    ) -> dict[str, Any]:
        if self.provider == "mock":
            return self._mock_json_response()
        if self.provider == "openai":
            response = self._client.responses.create(
                model=self.model,
                instructions=system_prompt,
                input=user_prompt,
                temperature=0.2,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": schema_name,
                        "schema": schema,
                        "strict": True,
                    }
                },
            )
            return json.loads(self._extract_output_text(response))
        if self.provider == "gemini":
            payload = self._gemini_generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                response_schema=schema,
            )
            return json.loads(self._extract_gemini_text(payload))
        if self.provider == "ollama":
            payload = self._ollama_generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                response_format=schema,
            )
            return json.loads(self._extract_ollama_text(payload))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unsupported LLM provider: {self.provider}",
        )

    def _ollama_generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        response_format: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        request_payload: dict[str, Any] = {
            "model": self.model,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if response_format is not None:
            request_payload["format"] = response_format

        try:
            response = self._client.post("/api/generate", json=request_payload)
            response.raise_for_status()
        except httpx.RequestError as exc:
            logger.exception("Could not connect to Ollama at %s", self.settings.ollama_base_url)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "Could not connect to Ollama. Verify that the local server is running "
                    f"at {self.settings.ollama_base_url}."
                ),
            ) from exc
        except httpx.HTTPStatusError as exc:
            logger.exception("Ollama returned an error response.")
            detail = exc.response.text.strip() or "Ollama returned an error."
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=detail,
            ) from exc

        return response.json()

    def _gemini_generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        response_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        request_payload: dict[str, Any] = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": system_prompt,
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": user_prompt,
                        }
                    ],
                }
            ],
            "generationConfig": {
                "temperature": temperature,
            },
        }

        if response_schema is not None:
            request_payload["generationConfig"]["responseMimeType"] = "application/json"
            request_payload["generationConfig"]["responseJsonSchema"] = response_schema

        try:
            response = self._client.post(
                f"/models/{self.model}:generateContent",
                json=request_payload,
            )
            response.raise_for_status()
        except httpx.RequestError as exc:
            logger.exception("Could not connect to Gemini at %s", self.settings.gemini_base_url)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "No se pudo conectar con Gemini. Verifica la red y la configuración de "
                    f"GEMINI_BASE_URL ({self.settings.gemini_base_url})."
                ),
            ) from exc
        except httpx.HTTPStatusError as exc:
            logger.exception("Gemini returned an error response.")
            detail = exc.response.text.strip() or "Gemini returned an error."
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=detail,
            ) from exc

        return response.json()

    def _extract_output_text(self, response: Any) -> str:
        output_text_parts: list[str] = []
        for item in getattr(response, "output", []):
            for content in getattr(item, "content", []):
                text_value = getattr(content, "text", None)
                if text_value:
                    output_text_parts.append(text_value)

        if output_text_parts:
            return "\n".join(output_text_parts).strip()

        if hasattr(response, "output_text") and response.output_text:
            return str(response.output_text).strip()

        logger.error("LLM response did not contain text output.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model returned an empty response.",
        )

    def _extract_ollama_text(self, response: dict[str, Any]) -> str:
        text_value = response.get("response")
        if isinstance(text_value, str) and text_value.strip():
            return text_value.strip()

        logger.error("Ollama response did not contain text output.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama returned an empty response.",
        )

    def _extract_gemini_text(self, response: dict[str, Any]) -> str:
        candidates = response.get("candidates")
        if isinstance(candidates, list):
            for candidate in candidates:
                if not isinstance(candidate, dict):
                    continue
                content = candidate.get("content")
                if not isinstance(content, dict):
                    continue
                parts = content.get("parts")
                if not isinstance(parts, list):
                    continue
                text_parts = [
                    part.get("text")
                    for part in parts
                    if isinstance(part, dict) and isinstance(part.get("text"), str) and part.get("text").strip()
                ]
                if text_parts:
                    return "\n".join(text_parts).strip()

        logger.error("Gemini response did not contain text output.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini devolvió una respuesta vacía.",
        )

    def _fallback_to_mock_or_raise(self, message: str) -> None:
        if self.settings.environment.lower() == "development":
            logger.warning("%s Falling back to mock provider in development.", message)
            self.provider = "mock"
            self.model = "mock"
            self._client = None
            return

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message,
        )

    def _mock_text_response(self, user_prompt: str) -> str:
        return (
            "Aquí tienes algunas ideas de proyecto ajustadas al contexto del estudiante:\n"
            "1. Analizar cómo los hábitos de estudio diarios influyen en el rendimiento académico de tu grado.\n"
            "2. Investigar si las campañas de reciclaje cambian la conducta de los estudiantes en el colegio.\n"
            "3. Explorar cómo las pausas cortas de ejercicio afectan la concentración durante clase.\n"
            "4. Estudiar cómo el uso de redes sociales impacta el cumplimiento de tareas escolares.\n\n"
            "Cada opción puede trabajarse con encuestas, observación o comparaciones simples. "
            "Cuéntame cuál te interesa más o qué te gustaría ajustar.\n\n"
            f"[Vista previa del proveedor mock basada en el prompt: {user_prompt[:120]}...]"
        )

    def _mock_json_response(self) -> dict[str, Any]:
        return {
            "title": "Relación entre las pausas cortas de ejercicio y la concentración en el aula",
            "problem_statement": (
                "Muchos estudiantes pierden la concentración durante clases largas, lo que puede afectar "
                "su participación y sus resultados de aprendizaje."
            ),
            "research_question": (
                "¿Cómo influyen las pausas cortas de ejercicio durante la jornada escolar en la concentración de los estudiantes?"
            ),
            "general_objective": (
                "Determinar si las pausas cortas de ejercicio mejoran la concentración de los estudiantes escolares."
            ),
            "specific_objectives": [
                "Identificar las principales dificultades de concentración durante la clase.",
                "Aplicar pausas cortas de ejercicio durante un periodo de observación definido.",
                "Comparar la concentración percibida antes y después de la intervención.",
            ],
            "methodology": (
                "Usar un enfoque mixto con encuestas breves, observación en el aula y comparación "
                "de autoevaluaciones de los estudiantes durante dos semanas."
            ),
            "expected_result": (
                "Se espera identificar si las pausas cortas de ejercicio mejoran la concentración y "
                "producir una recomendación práctica para el aula basada en los hallazgos."
            ),
        }
