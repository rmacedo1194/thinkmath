def build_final_proposal_prompt(survey_context: str, conversation_history: str) -> str:
    return (
        "Genera una propuesta estructurada de investigación escolar usando el siguiente contexto.\n\n"
        f"Contexto de la encuesta:\n{survey_context}\n\n"
        f"Historial de la conversación:\n{conversation_history}\n\n"
        "Devuelve una propuesta completa con un título concreto, planteamiento del problema, pregunta de investigación, "
        "un objetivo general, 3 o 4 objetivos específicos, una metodología viable y el resultado esperado. "
        "Mantén un alcance apropiado para un estudiante escolar. Redacta toda la propuesta en español."
    )
