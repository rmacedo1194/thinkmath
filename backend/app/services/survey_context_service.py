from __future__ import annotations

from app.models.student import Student
from app.models.survey import StudentSurvey


class SurveyContextService:
    def build_context(self, student: Student, survey: StudentSurvey) -> str:
        return (
            f"Student: {student.name}\n"
            f"Grade: {student.grade or 'Not provided'}\n"
            f"Section: {student.section or 'Not provided'}\n"
            f"Interests: {', '.join(survey.interests or []) or 'Not provided'}\n"
            f"Favorite subjects: {', '.join(survey.favorite_subjects or []) or 'Not provided'}\n"
            f"Skills: {', '.join(survey.skills or []) or 'Not provided'}\n"
            f"Preferred project type: {survey.preferred_project_type or 'Not provided'}\n"
            f"Preferred methodology: {survey.preferred_methodology or 'Not provided'}\n"
            f"Available time: {survey.available_time or 'Not provided'}\n"
            f"Difficulty preference: {survey.difficulty_preference or 'Not provided'}\n"
            f"Additional notes: {survey.additional_notes or 'None'}"
        )
