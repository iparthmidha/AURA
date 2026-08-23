"""Structured semantic memory service backed by SQLite."""

import logging
import re
from typing import Optional
from sqlalchemy import or_

from aura.persistence.db import DatabaseManager
from aura.persistence.models import MemoryCategory, MemoryRecord, utc_now
from aura.settings.service import SettingsService

logger = logging.getLogger(__name__)

# Patterns for sensitive credentials that must never be stored in memory
SENSITIVE_PATTERNS = [
    re.compile(r"(?i)\b(?:password|passwd|pwd)\s*(?:is|:|=)\s*\S+"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|bearer\s+[a-zA-Z0-9_\-\.]+)\b"),
    re.compile(r"(?i)\b(?:private[_-]?key|BEGIN\s+(?:RSA|OPENSSH|EC|DSA)?\s*PRIVATE\s+KEY)\b"),
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),  # Credit card numbers
    re.compile(r"(?i)\b(?:cvv|cvc|security\s+code)\s*(?:is|:|=)\s*\d{3,4}\b"),
    re.compile(r"(?i)\b(?:otp|one[ -]time[ -]password|verification\s+code)\s*(?:is|:|=)\s*\d{4,8}\b"),
]


def check_is_sensitive(text: str) -> bool:
    """Return True if text contains passwords, API keys, cards, or tokens."""
    if not text:
        return False
    for pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            return True
    return False


class MemoryService:
    """Manages structured long-term memory records with safety checks and deduplication."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        settings_service: Optional[SettingsService] = None,
    ) -> None:
        self._db = db_manager
        self._settings = settings_service

    def is_enabled(self) -> bool:
        """Check if memory feature is enabled in settings."""
        if self._settings:
            return self._settings.is_memory_enabled()
        return True

    def remember(
        self,
        topic: str,
        value: str,
        category: str = "FACT",
        context_summary: Optional[str] = None,
        user_explicit: bool = True,
    ) -> dict:
        """Create or update a structured memory record."""
        if not self.is_enabled():
            raise PermissionError("Long-term memory is currently disabled in Settings.")

        # Safety Check: Refuse passwords, secrets, card numbers
        if check_is_sensitive(topic) or check_is_sensitive(value):
            raise ValueError(
                "AURA refuses to store passwords, API keys, OTPs, authentication tokens, "
                "or payment card details in long-term memory."
            )

        # Validate category
        norm_cat = category.upper()
        if norm_cat not in MemoryCategory.__members__:
            norm_cat = MemoryCategory.FACT.value

        norm_topic = topic.strip()
        norm_val = value.strip()

        with self._db.session() as sess:
            # Deduplication check: Match same category and topic (case-insensitive)
            existing = (
                sess.query(MemoryRecord)
                .filter(
                    MemoryRecord.is_deleted == False,  # noqa: E712
                    MemoryRecord.category == norm_cat,
                    MemoryRecord.topic.ilike(norm_topic),
                )
                .first()
            )

            if existing:
                existing.value = norm_val
                existing.context_summary = context_summary or existing.context_summary
                existing.user_explicit = user_explicit
                existing.updated_at = utc_now()
                sess.flush()
                logger.info("[Memory] Updated existing memory %s: %s -> %s", existing.id, norm_topic, norm_val)
                return existing.to_dict()

            record = MemoryRecord(
                category=norm_cat,
                topic=norm_topic,
                value=norm_val,
                context_summary=context_summary,
                user_explicit=user_explicit,
                created_at=utc_now(),
                updated_at=utc_now(),
                is_deleted=False,
            )
            sess.add(record)
            sess.flush()
            logger.info("[Memory] Created memory %s: %s [%s] = %s", record.id, norm_cat, norm_topic, norm_val)
            return record.to_dict()

    def recall(
        self,
        query: str,
        category: Optional[str] = None,
        max_results: int = 5,
    ) -> list[dict]:
        """Query memory records using lexical relevance."""
        if not self.is_enabled():
            return []

        tokens = [t.lower() for t in re.split(r"\s+", query.strip()) if len(t) >= 2]
        if not tokens:
            return self.list_memories(category=category)[:max_results]

        with self._db.session() as sess:
            q = sess.query(MemoryRecord).filter(MemoryRecord.is_deleted == False)  # noqa: E712
            if category:
                q = q.filter(MemoryRecord.category == category.upper())

            # Filter candidates where topic or value contains at least one token
            clauses = []
            for token in tokens:
                clauses.append(MemoryRecord.topic.ilike(f"%{token}%"))
                clauses.append(MemoryRecord.value.ilike(f"%{token}%"))
            q = q.filter(or_(*clauses))

            candidates = q.all()

            # Rank candidates based on token overlap score
            def score(record: MemoryRecord) -> int:
                t_lower = (record.topic or "").lower()
                v_lower = (record.value or "").lower()
                match_count = 0
                for token in tokens:
                    if token in t_lower:
                        match_count += 3  # Higher weight for topic match
                    if token in v_lower:
                        match_count += 1
                return match_count

            ranked = sorted(candidates, key=score, reverse=True)
            return [r.to_dict() for r in ranked[:max_results]]

    def list_memories(self, category: Optional[str] = None) -> list[dict]:
        """List active memory records ordered by update timestamp."""
        if not self.is_enabled():
            return []

        with self._db.session() as sess:
            q = sess.query(MemoryRecord).filter(MemoryRecord.is_deleted == False)  # noqa: E712
            if category:
                q = q.filter(MemoryRecord.category == category.upper())
            q = q.order_by(MemoryRecord.updated_at.desc())
            return [r.to_dict() for r in q.all()]

    def get_memory(self, memory_id: str) -> Optional[dict]:
        """Fetch a single memory by ID."""
        with self._db.session() as sess:
            record = (
                sess.query(MemoryRecord)
                .filter(MemoryRecord.id == memory_id, MemoryRecord.is_deleted == False)  # noqa: E712
                .first()
            )
            return record.to_dict() if record else None

    def update_memory(
        self,
        memory_id: str,
        value: str,
        topic: Optional[str] = None,
    ) -> Optional[dict]:
        """Update an existing memory."""
        if not self.is_enabled():
            raise PermissionError("Long-term memory is currently disabled in Settings.")

        if check_is_sensitive(value) or (topic and check_is_sensitive(topic)):
            raise ValueError("AURA refuses to store sensitive credentials in memory.")

        with self._db.session() as sess:
            record = (
                sess.query(MemoryRecord)
                .filter(MemoryRecord.id == memory_id, MemoryRecord.is_deleted == False)  # noqa: E712
                .first()
            )
            if not record:
                return None

            record.value = value.strip()
            if topic:
                record.topic = topic.strip()
            record.updated_at = utc_now()
            sess.flush()
            logger.info("[Memory] Updated memory %s", memory_id)
            return record.to_dict()

    def forget(self, memory_id: str) -> bool:
        """Soft-delete a specific memory."""
        with self._db.session() as sess:
            record = (
                sess.query(MemoryRecord)
                .filter(MemoryRecord.id == memory_id, MemoryRecord.is_deleted == False)  # noqa: E712
                .first()
            )
            if not record:
                return False
            record.is_deleted = True
            record.updated_at = utc_now()
            logger.info("[Memory] Forgot memory %s (%s)", memory_id, record.topic)
            return True

    def clear_all(self) -> int:
        """Mark all active memories as deleted."""
        with self._db.session() as sess:
            records = sess.query(MemoryRecord).filter(MemoryRecord.is_deleted == False).all()  # noqa: E712
            count = len(records)
            for r in records:
                r.is_deleted = True
                r.updated_at = utc_now()
            logger.info("[Memory] Cleared all %d active memories", count)
            return count
