def build_chat_guidance_prompt(
    survey_context: str,
    conversation_history: str,
    latest_user_message: str,
) -> str:
    return (
        "Guía al estudiante hacia una propuesta final de investigación escolar.\n\n"
        f"Contexto de la encuesta:\n{survey_context}\n\n"
        f"Conversación hasta ahora:\n{conversation_history}\n\n"
        f"Último mensaje del estudiante:\n{latest_user_message}\n\n"
        "Responde como un mentor de investigación. Si el estudiante aún no se decide, ofrece 2 o 3 opciones "
        "más acotadas. Si falta información, haz una sola pregunta clara. Si ya hay suficiente información, "
        "ayuda a afinar el tema, las variables, el alcance y la metodología. Responde siempre en español."
    )
