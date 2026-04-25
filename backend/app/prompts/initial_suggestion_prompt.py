def build_initial_suggestion_prompt(survey_context: str, additional_context: str | None = None) -> str:
    prompt = (
        "Usando el contexto de la encuesta del estudiante, sugiere 4 ideas personalizadas de proyecto de investigación. "
        "Para cada idea incluye: título, por qué encaja con el estudiante, una sugerencia simple de metodología "
        "y una nota realista sobre dificultad y tiempo.\n\n"
        f"Contexto de la encuesta:\n{survey_context}\n"
    )
    if additional_context:
        prompt += f"\nContexto adicional del estudiante:\n{additional_context}\n"
    prompt += (
        "\nMantén un tono cercano, claro y conciso. Termina haciendo una sola pregunta de seguimiento "
        "que ayude a acotar la propuesta final."
    )
    return prompt
