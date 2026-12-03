"""answer(question): validate -> mask -> retrieve -> threshold -> LLM -> verify."""
import json
import logging
import re
import time

from app import config
from app.clients import embed, index, log_usage, openai_client
from app.masking import mask

log = logging.getLogger("answer")


def load(name: str) -> dict:
    return json.loads((config.PROMPT_DIR / name).read_text(encoding="utf-8"))


SYSTEM = load("system.json")
USER = load("user.json")
MESSAGES = load("messages.json")
SYSTEM_PROMPT = "\n".join([SYSTEM["role"], *SYSTEM["rules"], SYSTEM["output_format"]])

# Blocks advice to switch off protection, but allows "never disable antivirus".
UNSAFE = re.compile(
    r"(?<!never )(?<!not )(?<!n't )\b(disable|turn off|uninstall)\b"
    r"[^.\n]{0,40}\b(antivirus|defender|endpoint protection)", re.IGNORECASE)


def abstain(status: str) -> dict:
    # Fixed fallback text, used when the model's own reply can't be trusted or there is none.
    return {"answer": MESSAGES[status], "citations": [], "abstained": True, "status": status}


def retrieve(question: str) -> list:
    return index.query(
        vector=embed([question])[0],
        top_k=config.TOP_K,
        filter={"status": {"$eq": "current"}},
        include_metadata=True,
    ).matches


def generate(question: str, matches: list, history: str) -> dict:
    context = "\n\n".join(f"[{m.metadata['doc_id']}] {m.metadata['text']}" for m in matches)
    response = openai_client.chat.completions.create(
        model=config.CHAT_MODEL,
        # gpt-5 models reject a custom temperature.
        **({} if config.CHAT_MODEL.startswith("gpt-5") else {"temperature": config.TEMPERATURE}),
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER["template"].format(history=history or "(none)", context=context, question=question)},
        ],
    )
    log_usage("chat", response)
    return json.loads(response.choices[0].message.content)


def verify(result: dict, matches: list, follow_up: bool) -> dict:
    status = result.get("status")
    text = mask(result.get("answer", ""))
    if status not in ("answered", "clarify", "not_covered", "off_topic", "chat"):
        return abstain("not_covered")
    if status == "clarify" and follow_up:
        return abstain("not_covered")  # ask for detail once; still unclear means a ticket

    if status != "answered":
        # The model writes these short replies itself, in the employee's language.
        if not text or len(text) > 300 or UNSAFE.search(text):
            return abstain("not_covered" if status == "clarify" else status if status != "chat" else "off_topic")
        return {"answer": text, "citations": [], "abstained": True, "status": status}

    # A citation counts only if that article was really retrieved.
    retrieved = {m.metadata["doc_id"] for m in matches}
    citations = sorted(retrieved & set(result.get("citations", [])))
    if not text or not citations or UNSAFE.search(text):
        return abstain("not_covered")

    # KB-003 requires a phone call for P1, so don't rely on the model to remember.
    if re.search(r"\bP1\b", text) and "4357" not in text:
        text += "\n\n" + MESSAGES["p1"]
        citations = sorted({*citations, "KB-003"})

    return {"answer": text, "citations": citations, "abstained": False, "status": status}


def answer(question: str) -> dict:
    """The assignment's contract: {answer, citations, abstained}."""
    result = reply(question)
    result.pop("status")
    return result


def reply(question: str, history: list[dict] = ()) -> dict:
    """answer() plus status. history = earlier chat messages: {"role", "text", "status"}."""
    question = question.strip()
    if len(question) > config.MAX_QUESTION_CHARS or not re.search(r"[^\W\d_]{2}", question):
        return abstain("invalid")

    # Only masked text is used from here on.
    history = list(history)[-config.HISTORY_MESSAGES:]
    safe_question = mask(question)
    transcript = "\n".join(
        f"{'Employee' if m['role'] == 'user' else 'Assistant'}: {mask(m['text'])}" for m in history)
    # Search with the employee's recent messages too, so "still not working" finds the right article.
    recent = [mask(m["text"]) for m in history if m["role"] == "user"][-2:]
    search_text = "\n".join([*recent, safe_question])
    follow_up = bool(history) and history[-1].get("status") == "clarify"

    log.info("QUESTION  %r (%d earlier messages)", safe_question, len(history))
    started, score = time.perf_counter(), 0.0
    try:
        matches = retrieve(search_text)
        score = matches[0].score if matches else 0.0
        if score < config.SIM_THRESHOLD:
            matches = []  # nothing close: the model gets no KB text, so it cannot answer
        result = verify(generate(safe_question, matches, transcript), matches, follow_up)
    except Exception as error:
        log.error("ERROR     %s", type(error).__name__)
        result = abstain("error")

    log.info("RESULT    %s %s | score %.3f | %.1fs\n", result["status"], ", ".join(result["citations"]),
             score, time.perf_counter() - started)
    return result
