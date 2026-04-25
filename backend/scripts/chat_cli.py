#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"
REPORTS_DIR = ROOT_DIR / "reports"


@dataclass
class SentimentResult:
    label: str
    score: float
    confidence: float
    rationale: str
    source: str


@dataclass
class UserTurnRecord:
    turn_number: int
    user_message: str
    assistant_reply: str
    sentiment: SentimentResult | None


class BackendAPI:
    def __init__(self, base_url: str, api_prefix: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_prefix = api_prefix
        self.client = httpx.Client(base_url=self.base_url, timeout=180.0)

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def create_student(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{self.api_prefix}/students", payload)

    def create_survey(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{self.api_prefix}/surveys", payload)

    def get_initial_suggestions(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{self.api_prefix}/chat/suggestions", payload)

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{self.api_prefix}/chat", payload)

    def finalize_proposal(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"{self.api_prefix}/proposals/finalize", payload)

    def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        return self._request("GET", f"{self.api_prefix}/conversations/{conversation_id}")

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        response = self.client.request(method, path, json=payload)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = response.text.strip() or str(exc)
            raise RuntimeError(f"{method} {path} failed: {detail}") from exc
        return response.json()


class SentimentAnalyzer:
    def __init__(self, model: str, base_url: str) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=120.0)

    def analyze_user_message(self, message: str, assistant_reply: str) -> SentimentResult:
        schema = {
            "type": "object",
            "properties": {
                "label": {
                    "type": "string",
                    "enum": [
                        "positive",
                        "neutral",
                        "curious",
                        "engaged",
                        "confused",
                        "frustrated",
                        "anxious",
                    ],
                },
                "score": {"type": "number"},
                "confidence": {"type": "number"},
                "rationale": {"type": "string"},
            },
            "required": ["label", "score", "confidence", "rationale"],
            "additionalProperties": False,
        }
        prompt = (
            "Classify the sentiment and engagement level of the user message in a research-chat context. "
            "Focus on the emotional state of the user, not the assistant. "
            "Return JSON only. "
            "Use score from -1.0 to 1.0 where -1 is very negative/distressed, 0 is neutral, and 1 is very positive/engaged.\n\n"
            f"User message:\n{message}\n\n"
            f"Assistant reply:\n{assistant_reply}\n"
        )

        try:
            response = self.client.post(
                "/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": schema,
                    "options": {"temperature": 0.1},
                },
            )
            response.raise_for_status()
            raw_text = response.json().get("response", "").strip()
            if not raw_text:
                raise ValueError("Empty sentiment response from Ollama.")
            payload = json.loads(raw_text)
            return SentimentResult(
                label=str(payload["label"]),
                score=max(-1.0, min(1.0, float(payload["score"]))),
                confidence=max(0.0, min(1.0, float(payload["confidence"]))),
                rationale=str(payload["rationale"]),
                source="ollama",
            )
        except Exception:
            return self._fallback_sentiment(message)

    def _fallback_sentiment(self, message: str) -> SentimentResult:
        lowered = message.lower()
        positive_words = {"good", "great", "nice", "clear", "perfect", "thanks", "interesting", "like"}
        negative_words = {"bad", "confused", "lost", "hard", "frustrated", "angry", "annoyed", "stress"}
        question_words = {"how", "what", "why", "which", "can", "could", "would"}

        score = 0.0
        label = "neutral"
        rationale = "Fallback lexical classifier detected a neutral tone."

        if any(word in lowered for word in negative_words):
            score = -0.45
            label = "confused" if "confused" in lowered or "lost" in lowered else "frustrated"
            rationale = "Fallback lexical classifier detected negative or difficulty-related wording."
        elif any(word in lowered for word in positive_words):
            score = 0.45
            label = "positive"
            rationale = "Fallback lexical classifier detected positive or appreciative wording."
        elif "?" in message or any(lowered.startswith(word) for word in question_words):
            score = 0.2
            label = "curious"
            rationale = "Fallback lexical classifier detected a question-oriented tone."

        return SentimentResult(
            label=label,
            score=score,
            confidence=0.35,
            rationale=rationale,
            source="fallback",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Interactive CLI that simulates the frontend against the backend API."
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("BASE_URL", "http://127.0.0.1:8000"),
        help="Backend base URL.",
    )
    parser.add_argument(
        "--api-prefix",
        default=os.getenv("API_PREFIX", "/api/v1"),
        help="API prefix.",
    )
    parser.add_argument(
        "--ollama-base-url",
        default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        help="Ollama base URL for sentiment analysis.",
    )
    parser.add_argument(
        "--sentiment-model",
        default=os.getenv("SENTIMENT_MODEL", os.getenv("LLM_MODEL", "gemma4:e4b")),
        help="Model used for sentiment analysis.",
    )
    parser.add_argument(
        "--report-file",
        default="",
        help="Optional JSON file path for the final report.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with canned answers and two chat turns instead of interactive prompts.",
    )
    parser.add_argument(
        "--disable-sentiment",
        action="store_true",
        help="Skip per-turn sentiment analysis to speed up local testing.",
    )
    return parser.parse_args()


def prompt_non_empty(label: str) -> str:
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print("Value required.")


def prompt_optional(label: str) -> str | None:
    value = input(f"{label} (optional): ").strip()
    return value or None


def prompt_csv_list(label: str) -> list[str]:
    while True:
        raw_value = input(f"{label} (comma separated): ").strip()
        items = [item.strip() for item in raw_value.split(",") if item.strip()]
        if items:
            return items
        print("Enter at least one value.")


def print_section(title: str) -> None:
    print(f"\n=== {title} ===")


def collect_student_payload() -> dict[str, Any]:
    print_section("Student")
    return {
        "name": prompt_non_empty("Name"),
        "grade": prompt_non_empty("Grade"),
        "section": prompt_non_empty("Section"),
    }


def collect_survey_payload(student_id: str) -> dict[str, Any]:
    print_section("Survey")
    return {
        "student_id": student_id,
        "favorite_subjects": prompt_csv_list("Favorite subjects"),
        "interests": prompt_csv_list("Interests"),
        "skills": prompt_csv_list("Skills"),
        "preferred_project_type": prompt_non_empty("Preferred project type"),
        "preferred_methodology": prompt_non_empty("Preferred methodology"),
        "available_time": prompt_non_empty("Available time"),
        "difficulty_preference": prompt_non_empty("Difficulty preference"),
        "additional_notes": prompt_optional("Additional notes"),
    }


def demo_student_payload() -> dict[str, Any]:
    suffix = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    return {
        "name": f"CLI Demo Student {suffix}",
        "grade": "10th grade",
        "section": "A",
    }


def demo_survey_payload(student_id: str) -> dict[str, Any]:
    return {
        "student_id": student_id,
        "favorite_subjects": ["Biology", "Technology"],
        "interests": ["AI", "health", "education"],
        "skills": ["teamwork", "communication"],
        "preferred_project_type": "research",
        "preferred_methodology": "survey",
        "available_time": "2 weeks",
        "difficulty_preference": "medium",
        "additional_notes": "I prefer something practical and feasible in school.",
    }


def demo_messages() -> list[str]:
    return [
        "I like the most practical option. Narrow it to something realistic for a two-week school project.",
        "I prefer something simple and clear because I do not want to get stuck with difficult data.",
    ]


def run_chat_loop(
    api: BackendAPI,
    sentiment_analyzer: SentimentAnalyzer | None,
    student_id: str,
    conversation_id: str,
    messages: list[str] | None = None,
) -> list[UserTurnRecord]:
    turn_records: list[UserTurnRecord] = []
    scripted_messages = messages[:] if messages else None

    print_section("Chat")
    print("Write your message and press Enter.")
    print("Commands: /finalize to finish and generate the report, /exit to stop without proposal.")

    while True:
        if scripted_messages is not None:
            if not scripted_messages:
                user_message = "/finalize"
            else:
                user_message = scripted_messages.pop(0)
                print(f"You: {user_message}")
        else:
            user_message = input("You: ").strip()

        if not user_message:
            continue

        if user_message == "/exit":
            break

        if user_message == "/finalize":
            return turn_records

        chat_response = api.chat(
            {
                "student_id": student_id,
                "conversation_id": conversation_id,
                "message": user_message,
            }
        )
        assistant_reply = chat_response["reply"]
        print(f"\nAssistant:\n{assistant_reply}\n")

        sentiment: SentimentResult | None = None
        if sentiment_analyzer is not None:
            sentiment = sentiment_analyzer.analyze_user_message(user_message, assistant_reply)
            print(
                "Sentiment:"
                f" label={sentiment.label}"
                f" score={sentiment.score:.2f}"
                f" confidence={sentiment.confidence:.2f}"
                f" source={sentiment.source}"
            )
        else:
            print("Sentiment: disabled")

        turn_records.append(
            UserTurnRecord(
                turn_number=len(turn_records) + 1,
                user_message=user_message,
                assistant_reply=assistant_reply,
                sentiment=sentiment,
            )
        )

    return turn_records


def summarize_turns(turn_records: list[UserTurnRecord]) -> dict[str, Any]:
    if not turn_records:
        return {
            "turn_count": 0,
            "sentiment_enabled": False,
            "average_sentiment_score": 0.0,
            "dominant_label": "no_user_turns",
            "label_counts": {},
            "risk_flags": [],
            "trajectory": "no_user_turns",
        }

    sentiments = [record.sentiment for record in turn_records if record.sentiment is not None]
    if not sentiments:
        return {
            "turn_count": len(turn_records),
            "sentiment_enabled": False,
            "average_sentiment_score": None,
            "dominant_label": "disabled",
            "label_counts": {},
            "risk_flags": [],
            "trajectory": "disabled",
        }

    scores = [sentiment.score for sentiment in sentiments]
    labels = [sentiment.label for sentiment in sentiments]
    label_counts = Counter(labels)
    average_score = sum(scores) / len(scores)

    midpoint = max(1, len(scores) // 2)
    first_half_avg = sum(scores[:midpoint]) / len(scores[:midpoint])
    second_half_avg = sum(scores[midpoint:]) / len(scores[midpoint:]) if scores[midpoint:] else first_half_avg
    delta = second_half_avg - first_half_avg

    if delta > 0.15:
        trajectory = "improving"
    elif delta < -0.15:
        trajectory = "worsening"
    else:
        trajectory = "stable"

    risk_flags: list[str] = []
    if label_counts.get("frustrated", 0) > 0:
        risk_flags.append("frustration_detected")
    if label_counts.get("confused", 0) > 0:
        risk_flags.append("confusion_detected")
    if label_counts.get("anxious", 0) > 0:
        risk_flags.append("anxiety_detected")
    if average_score < -0.2:
        risk_flags.append("overall_negative_trend")

    return {
        "turn_count": len(turn_records),
        "sentiment_enabled": True,
        "average_sentiment_score": round(average_score, 3),
        "dominant_label": label_counts.most_common(1)[0][0],
        "label_counts": dict(label_counts),
        "risk_flags": risk_flags,
        "trajectory": trajectory,
    }


def build_report(
    student: dict[str, Any],
    survey: dict[str, Any],
    initial_suggestions: dict[str, Any],
    final_proposal: dict[str, Any] | None,
    turn_records: list[UserTurnRecord],
    conversation: dict[str, Any] | None,
) -> dict[str, Any]:
    summary = summarize_turns(turn_records)
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "student": student,
        "survey": survey,
        "conversation_id": initial_suggestions["conversation_id"],
        "initial_assistant_reply": initial_suggestions["reply"],
        "final_proposal": final_proposal,
        "sentiment_summary": summary,
        "turns": [
            {
                "turn_number": record.turn_number,
                "user_message": record.user_message,
                "assistant_reply": record.assistant_reply,
                "sentiment": asdict(record.sentiment) if record.sentiment is not None else None,
            }
            for record in turn_records
        ],
        "conversation_snapshot": conversation,
    }


def save_report(report: dict[str, Any], report_file: str) -> Path:
    REPORTS_DIR.mkdir(exist_ok=True)
    if report_file:
        path = Path(report_file).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
    else:
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = REPORTS_DIR / f"chat_report_{timestamp}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return path


def print_report_summary(report: dict[str, Any], report_path: Path) -> None:
    summary = report["sentiment_summary"]
    print_section("Final Report")
    print(f"Report file: {report_path}")
    print(f"Conversation ID: {report['conversation_id']}")
    print(f"User turns: {summary['turn_count']}")
    print(f"Sentiment enabled: {summary['sentiment_enabled']}")
    print(f"Average sentiment score: {summary['average_sentiment_score']}")
    print(f"Dominant label: {summary['dominant_label']}")
    print(f"Trajectory: {summary['trajectory']}")
    print(f"Risk flags: {', '.join(summary['risk_flags']) or 'none'}")

    if report["final_proposal"]:
        print("\nFinal proposal title:")
        print(report["final_proposal"]["title"])


def main() -> int:
    load_dotenv(ENV_FILE)
    args = parse_args()

    api = BackendAPI(base_url=args.base_url, api_prefix=args.api_prefix)
    sentiment_analyzer = None
    if not args.disable_sentiment:
        sentiment_analyzer = SentimentAnalyzer(
            model=args.sentiment_model,
            base_url=args.ollama_base_url,
        )

    try:
        print_section("Health")
        health = api.health()
        print(json.dumps(health, indent=2))

        student_payload = demo_student_payload() if args.demo else collect_student_payload()
        student = api.create_student(student_payload)
        print_section("Student Created")
        print(json.dumps(student, indent=2))

        survey_payload = (
            demo_survey_payload(student["id"])
            if args.demo
            else collect_survey_payload(student["id"])
        )
        survey = api.create_survey(survey_payload)
        print_section("Survey Submitted")
        print(json.dumps(survey, indent=2))

        additional_context = (
            "Focus on practical topics that can be executed inside a school with limited time."
            if args.demo
            else prompt_optional("Additional context for initial suggestions")
        )

        initial_suggestions = api.get_initial_suggestions(
            {
                "student_id": student["id"],
                "additional_context": additional_context,
            }
        )
        print_section("Initial Suggestions")
        print(initial_suggestions["reply"])

        turn_records = run_chat_loop(
            api=api,
            sentiment_analyzer=sentiment_analyzer,
            student_id=student["id"],
            conversation_id=initial_suggestions["conversation_id"],
            messages=demo_messages() if args.demo else None,
        )

        final_proposal = None
        if turn_records:
            print_section("Finalizing Proposal")
            final_proposal = api.finalize_proposal(
                {
                    "student_id": student["id"],
                    "conversation_id": initial_suggestions["conversation_id"],
                }
            )
            print(json.dumps(final_proposal, indent=2))
        else:
            print("\nNo user turns recorded. Proposal generation skipped.")

        conversation = api.get_conversation(initial_suggestions["conversation_id"])
        report = build_report(
            student=student,
            survey=survey,
            initial_suggestions=initial_suggestions,
            final_proposal=final_proposal,
            turn_records=turn_records,
            conversation=conversation,
        )
        report_path = save_report(report, args.report_file)
        print_report_summary(report, report_path)
        return 0
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        return 130
    except Exception as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
