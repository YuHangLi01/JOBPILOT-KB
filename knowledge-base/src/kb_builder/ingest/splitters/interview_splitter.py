"""
Interview per-turn splitter.

Strategy:
  Each InterviewTurn becomes one chunk (plus an optional "full_summary" chunk
  prepended if there is header metadata to anchor the document in retrieval).

  Turns that are too short (<= MIN_TURN_LEN chars) are merged with the
  following turn of the same stage to avoid fragment noise.

Output: list[InterviewChunk] — each chunk ready to embed and insert into interview_kb.
"""

from __future__ import annotations

from dataclasses import dataclass

from kb_builder.schema import StructuredInterview, InterviewTurn

MIN_TURN_LEN = 20
_MERGE_SEPARATOR = "\n"


@dataclass
class InterviewChunk:
    doc_id: str
    text: str
    source_id: str          # interview_id
    chunk_index: int
    turn_ids: list[int]     # 1-based turn numbers included (may be >1 after merge)
    stage: str
    role: str               # "interviewer" | "candidate" | "mixed" (after merge)

    # Metadata from the parent StructuredInterview
    company: str
    position: str
    level: str
    year: int | None


def _merge_short_turns(turns: list[InterviewTurn]) -> list[list[InterviewTurn]]:
    """
    Group turns so that short turns are absorbed into a neighbor.
    Returns a list of groups; each group becomes one chunk.
    """
    groups: list[list[InterviewTurn]] = []
    pending: list[InterviewTurn] = []

    for turn in turns:
        pending.append(turn)
        # Flush if the combined content is long enough or we hit a role boundary
        combined = " ".join(t.content for t in pending)
        if len(combined) >= MIN_TURN_LEN:
            groups.append(list(pending))
            pending = []

    # Attach any leftover short turns to the last group
    if pending:
        if groups:
            groups[-1].extend(pending)
        else:
            groups.append(pending)

    return groups


def split_interview(interview: StructuredInterview) -> list[InterviewChunk]:
    """
    Convert a StructuredInterview into a list of InterviewChunk objects.

    Produces one chunk per turn (after optional merging of short turns).
    Also prepends a header chunk containing company / position context so that
    purely keyword-based retrieval can find the document via metadata.
    """
    chunks: list[InterviewChunk] = []
    meta = dict(
        source_id=interview.interview_id,
        company=interview.company,
        position=interview.position,
        level=interview.level or "",
        year=interview.year,
    )

    # --- 0. Header / context chunk ---
    header_parts = [
        f"公司: {interview.company}",
        f"职位: {interview.position}",
    ]
    if interview.level:
        header_parts.append(f"级别: {interview.level}")
    if interview.year:
        header_parts.append(f"年份: {interview.year}")
    stages_str = "、".join(dict.fromkeys(interview.stage_labels))
    header_parts.append(f"面试阶段: {stages_str}")

    chunks.append(
        InterviewChunk(
            doc_id=f"iv-{interview.interview_id}-header",
            text="\n".join(header_parts),
            chunk_index=0,
            turn_ids=[],
            stage="header",
            role="meta",
            **meta,
        )
    )

    # --- 1. Per-turn (or merged) chunks ---
    turn_groups = _merge_short_turns(interview.turns)

    for idx, group in enumerate(turn_groups, start=1):
        turn_ids = [t.turn_id for t in group]

        # Determine stage and role for the group
        stage = group[0].stage  # take stage from first turn in group
        roles = {t.role for t in group}
        role = next(iter(roles)) if len(roles) == 1 else "mixed"

        # Format text: for multi-turn groups, prefix each line with role label
        if len(group) == 1:
            text = group[0].content.strip()
        else:
            lines = []
            for t in group:
                prefix = "面试官" if t.role == "interviewer" else "候选人"
                lines.append(f"{prefix}: {t.content.strip()}")
            text = _MERGE_SEPARATOR.join(lines)

        chunks.append(
            InterviewChunk(
                doc_id=f"iv-{interview.interview_id}-{idx}",
                text=text,
                chunk_index=idx,
                turn_ids=turn_ids,
                stage=stage,
                role=role,
                **meta,
            )
        )

    return chunks
