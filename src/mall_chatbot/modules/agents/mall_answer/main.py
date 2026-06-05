"""Mall answer agent."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from src.libs.llm.client.base import BaseLLM
from src.libs.llm.prompt_manager.base import BasePromptManager
from src.mall_chatbot.modules.agents.base import BaseAgent
from src.mall_chatbot.modules.tools.shop_count import ShopCountTool
from src.mall_chatbot.modules.tools.shop_lookup import ShopLookupTool
from src.mall_chatbot.modules.tools.shop_search import ShopSearchTool
from src.mall_chatbot.modules.tools.shop_source_formatter import ShopSourceFormatterTool
from src.mall_chatbot.modules.workflows.mall_chatbot.state import MallChatbotState


@dataclass(frozen=True)
class MallQueryPlan:
    """Deterministic retrieval plan for one user query."""

    intent: str
    semantic_query: str
    filters: dict[str, Any]
    shop_name: str | None = None
    mall_name: str | None = None
    category: str | None = None
    floor: str | None = None
    is_count: bool = False
    time_minutes: int | None = None
    unsupported_subject: str | None = None
    unavailable_reason: str | None = None


class MallAnswerAgent(BaseAgent):
    """Coordinate mall chatbot tools and grounded answer generation."""

    SYSTEM_PROMPT = (
        "You are a mall information chatbot. Answer only from the provided source "
        "records. If source records are provided, answer from them and do not say "
        "the information is unavailable. If the sources do not contain the requested "
        "fact, say that the information is unavailable in the shop data. Do not use "
        "outside knowledge. Answer in the same language as the user's question."
    )
    UNAVAILABLE_RESPONSE = (
        "I do not have that information in the available shop data."
    )
    USER_PROMPT_TEMPLATE = (
        "Question:\n"
        "{query}\n\n"
        "Source records:\n"
        "{context}\n\n"
        "Answer in the same language as the question. "
        "Answer concisely. If the question asks which shops match, list every "
        "shop_name from the provided source records. Mention relevant mall, floor, "
        "category, description, or hours only when supported by the source records."
    )

    MALL_ALIASES = {
        "ICONSIAM": ("iconsiam", "icon siam", "icon-siam", "ไอคอนสยาม"),
        "Siam Center": ("siam center", "siam-center", "สยามเซ็นเตอร์"),
        "Siam Paragon": ("siam paragon", "siam-paragon", "สยามพารากอน"),
    }
    CATEGORY_ALIASES = {
        "Sports": (
            "sport",
            "sports",
            "athletic",
            "running",
            "run",
            "shoe",
            "shoes",
            "sneaker",
            "sneakers",
            "กีฬา",
            "รองเท้า",
            "รองเท้าวิ่ง",
            "วิ่ง",
        ),
        "Electronics": ("electronics", "electronic", "gadget", "phone", "apple"),
        "Cafe": ("cafe", "coffee", "starbucks", "กาแฟ", "คาเฟ่", "ร้านกาแฟ"),
        "Fashion": ("fashion", "clothes", "clothing", "apparel", "แฟชั่น", "เสื้อผ้า"),
        "Beauty": ("beauty", "cosmetic", "skincare", "makeup", "บิวตี้", "เครื่องสำอาง", "ความงาม"),
        "Books": ("book", "books", "bookstore", "หนังสือ"),
        "Supermarket": ("supermarket", "grocery", "groceries", "market", "ซูเปอร์", "ซูเปอร์มาร์เก็ต"),
        "Jewelry": ("jewelry", "jewellery", "watch", "rolex", "นาฬิกา", "เครื่องประดับ"),
    }
    SHOP_ALIASES = {
        "Nike": ("nike", "ไนกี้"),
        "Apple Store": ("apple store", "apple", "แอปเปิล", "แอปเปิลสโตร์"),
        "Starbucks": ("starbucks", "สตาร์บัคส์", "สตาร์บัค"),
        "Zara": ("zara", "ซาร่า"),
        "Sephora": ("sephora", "เซโฟร่า"),
        "Adidas": ("adidas", "อาดิดาส"),
        "Kinokuniya": ("kinokuniya", "คิโนะคุนิยะ"),
        "Gourmet Market": ("gourmet market", "กูร์เมต์ มาร์เก็ต", "กูร์เมต์"),
        "Rolex": ("rolex", "โรเล็กซ์"),
        "Uniqlo": ("uniqlo", "ยูนิโคล่", "ยูนิโคล"),
        "Lush": ("lush", "ลัช"),
        "H&M": ("h&m", "h and m", "hm", "เอชแอนด์เอ็ม"),
    }
    UNSUPPORTED_CATEGORY_TERMS = (
        "japanese restaurant",
        "japanese food",
        "sushi",
        "restaurant",
        "cinema",
        "movie",
        "bank",
        "อาหารญี่ปุ่น",
        "ร้านอาหารญี่ปุ่น",
        "ซูชิ",
        "ข้าวแกง",
        "ร้านข้าวแกง",
        "โรงหนัง",
        "ธนาคาร",
    )
    COUNT_TERMS = ("how many", "count", "number of", "กี่ร้าน", "มีกี่")
    FOLLOWUP_TERMS = (
        "of them",
        "of those",
        "of these",
        "amongst them",
        "among them",
        "พวกนั้น",
        "พวกนี้",
        "เหล่านั้น",
        "เหล่านี้",
        "อันนั้น",
        "ร้านเหล่านั้น",
        "ร้านเหล่านี้",
        "ดังกล่าว",
        "แล้ว",
        "ละ",
        "ล่ะ",
        "ง่ะ",
        "อ่ะ",
        "อะ",
    )
    FOLLOWUP_PATTERN = re.compile(
        r"\b(those|them|these|they|it|its|ones?|that\s+one|this\s+one)\b"
    )
    TIME_TERMS = (
        "open",
        "opening",
        "close",
        "closing",
        "hours",
        "after",
        "before",
        "เปิด",
        "ปิด",
        "กี่โมง",
        "หลัง",
        "ก่อน",
    )

    def __init__(
        self,
        llm: BaseLLM,
        search_tool: ShopSearchTool,
        lookup_tool: ShopLookupTool,
        count_tool: ShopCountTool,
        source_formatter: ShopSourceFormatterTool,
        prompt_manager: BasePromptManager | None = None,
        system_prompt_name: str = "mall_answer_system",
        user_prompt_name: str = "mall_answer_user",
        default_k: int = 5,
        count_limit: int = 100,
        min_score: float = 0.2,
    ):
        self.llm = llm
        self.search_tool = search_tool
        self.lookup_tool = lookup_tool
        self.count_tool = count_tool
        self.source_formatter = source_formatter
        self.prompt_manager = prompt_manager
        self.system_prompt_name = system_prompt_name
        self.user_prompt_name = user_prompt_name
        self.default_k = default_k
        self.count_limit = count_limit
        self.min_score = min_score

    def execute(self, state: MallChatbotState) -> MallChatbotState:
        """Answer one mall chatbot query with request-scoped state.

        ``state['context']`` carries the prior turn's resolved scope (when the
        workflow runs with conversation memory). An anaphoric follow-up such as
        "which of those are open after 9pm?" inherits that scope so the plan is
        resolved against the same mall/category/floor as the previous turn.
        """
        query = state["query"]
        prior_context = dict(state.get("context") or {})
        plan = self.plan(query, context=prior_context)
        steps = list(state.get("steps") or [])
        steps.append({"name": "plan", "data": asdict(plan)})

        if plan.unavailable_reason:
            return self._finish(
                state=state,
                plan=plan,
                steps=steps,
                response=self._unavailable_response(query),
                sources=[],
            )

        if plan.is_count:
            sources = self._retrieve_for_count(plan)
            normalized_sources = self.source_formatter.normalize_sources(sources)
            count = self.count_tool.count_sources(normalized_sources)
            steps.append({"name": "count", "data": {"count": count}})
            response = self._format_count_response(
                count=count,
                plan=plan,
                query=query,
            )
            return self._finish(
                state=state,
                plan=plan,
                steps=steps,
                response=response,
                sources=normalized_sources,
            )

        sources = self._retrieve_sources(plan)
        grounded_sources = self._filter_by_score(sources)
        normalized_sources = self.source_formatter.normalize_sources(grounded_sources)
        steps.append({"name": "retrieve", "data": {"source_count": len(normalized_sources)}})

        if not normalized_sources:
            return self._finish(
                state=state,
                plan=plan,
                steps=steps,
                response=self._unavailable_response(query),
                sources=[],
            )

        attribute_response = self._format_single_source_attribute_response(
            query=query,
            sources=normalized_sources,
        )
        if attribute_response:
            response = attribute_response
        elif self._should_format_source_list(query=query, plan=plan, sources=normalized_sources):
            response = self._format_source_list_response(normalized_sources, query=query)
        else:
            response = self._generate_answer(query=query, sources=normalized_sources)
        return self._finish(
            state=state,
            plan=plan,
            steps=steps,
            response=response,
            sources=normalized_sources,
        )

    def plan(
        self,
        query: str,
        context: dict[str, Any] | None = None,
    ) -> MallQueryPlan:
        """Create a deterministic plan from known slots and filters.

        When ``context`` (the prior turn's resolved scope) is provided and the
        query is an anaphoric follow-up, missing slots are inherited so the new
        plan refines the previous scope instead of starting from scratch.
        """
        text = query.lower()
        shop_name = self._match_alias(text, self.SHOP_ALIASES)
        mall_name = self._match_alias(text, self.MALL_ALIASES)
        category = self._match_alias(text, self.CATEGORY_ALIASES)
        floor = self._extract_floor(text)
        time_minutes, time_filter = self._extract_time_filter(text)
        unsupported_subject = self._match_unsupported_subject(text)

        if self._is_followup(text, context):
            shop_name = shop_name or context.get("shop_name")
            mall_name = mall_name or context.get("mall_name")
            category = category or context.get("category")
            floor = floor or context.get("floor")
            unsupported_subject = unsupported_subject or context.get("unsupported_subject")

        unavailable_reason = None
        if not category and not shop_name and unsupported_subject:
            unavailable_reason = "unsupported_category"

        filters: dict[str, Any] = {}
        if mall_name:
            filters["mall_name"] = mall_name
        if category:
            filters["category"] = category
        if floor:
            filters["floor"] = floor
        if shop_name:
            filters["shop_name"] = shop_name
        filters.update(time_filter)

        intent = "count" if self._is_count_query(text) else "answer"
        if time_filter:
            intent = "time_count" if intent == "count" else "time_answer"
        elif shop_name:
            intent = "shop_lookup"

        return MallQueryPlan(
            intent=intent,
            semantic_query=query,
            filters=filters,
            shop_name=shop_name,
            mall_name=mall_name,
            category=category,
            floor=floor,
            is_count=self._is_count_query(text),
            time_minutes=time_minutes,
            unsupported_subject=unsupported_subject,
            unavailable_reason=unavailable_reason,
        )

    def _retrieve_sources(self, plan: MallQueryPlan) -> list[dict[str, Any]]:
        if plan.time_minutes is not None and plan.filters:
            return self.lookup_tool.execute(plan.filters, limit=self.count_limit)

        if plan.filters and self._has_only_exact_filters(plan.filters):
            limit = self.default_k if plan.shop_name else self.count_limit
            sources = self.lookup_tool.execute(plan.filters, limit=limit)
            if sources:
                return sources

        k = self.count_limit if plan.time_minutes is not None else self.default_k
        return self.search_tool.execute(
            query=plan.semantic_query,
            filters=plan.filters or None,
            k=k,
        )

    def _retrieve_for_count(self, plan: MallQueryPlan) -> list[dict[str, Any]]:
        if self._has_only_exact_filters(plan.filters):
            return self.count_tool.execute(
                filters=plan.filters,
                limit=self.count_limit,
            )["sources"]

        return self.search_tool.execute(
            query=plan.semantic_query,
            filters=plan.filters or None,
            k=self.count_limit,
        )

    def _generate_answer(self, query: str, sources: list[dict[str, Any]]) -> str:
        context = self.source_formatter.format_context(sources)
        prompt_template = self._get_prompt_text(
            name=self.user_prompt_name,
            fallback=self.USER_PROMPT_TEMPLATE,
        )
        system_prompt = self._get_prompt_text(
            name=self.system_prompt_name,
            fallback=self.SYSTEM_PROMPT,
        )
        prompt = self._render_prompt_template(
            template=prompt_template,
            query=query,
            context=context,
        )
        return self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=500,
        )

    def _get_prompt_text(self, name: str, fallback: str) -> str:
        if self.prompt_manager is None or not self.prompt_manager.is_available():
            return fallback

        prompt = self.prompt_manager.get_prompt(name)
        return self._coerce_prompt_text(prompt)

    @staticmethod
    def _coerce_prompt_text(prompt: Any) -> str:
        if isinstance(prompt, str):
            return prompt
        if isinstance(prompt, dict):
            value = prompt.get("prompt") or prompt.get("text")
            if value is not None:
                return str(value)
        value = getattr(prompt, "prompt", None) or getattr(prompt, "text", None)
        if value is not None:
            return str(value)
        return str(prompt)

    @staticmethod
    def _render_prompt_template(template: str, query: str, context: str) -> str:
        try:
            return template.format(query=query, context=context)
        except KeyError as exc:
            raise ValueError(f"Unknown prompt variable: {exc.args[0]}") from exc

    def _filter_by_score(self, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not sources:
            return []
        if all(source.get("score") is None for source in sources):
            return sources
        return [
            source
            for source in sources
            if source.get("score") is None or source.get("score", 0) >= self.min_score
        ]

    def _format_count_response(self, count: int, plan: MallQueryPlan, query: str = "") -> str:
        if count == 0:
            return self._unavailable_response(query)

        labels = []
        if plan.mall_name:
            labels.append(plan.mall_name)
        if plan.category:
            labels.append(plan.category)
        if plan.floor:
            labels.append(f"ชั้น {plan.floor}" if self._is_thai_query(query) else f"floor {plan.floor}")

        if self._is_thai_query(query):
            qualifier = f"ที่ตรงกับ {', '.join(labels)} " if labels else ""
            return f"มีร้าน{qualifier}ทั้งหมด {count} ร้านในข้อมูลร้านค้า"

        qualifier = " matching " + ", ".join(labels) if labels else ""
        plural = "shop" if count == 1 else "shops"
        return f"There are {count}{qualifier} {plural} in the available shop data."

    @staticmethod
    def _should_format_source_list(
        query: str,
        plan: MallQueryPlan,
        sources: list[dict[str, Any]],
    ) -> bool:
        text = query.lower()
        asks_for_shop_list = "which" in text and "shop" in text
        asks_in_thai = any(
            term in text
            for term in ("ร้านไหน", "มีอะไร", "มีอะไรบ้าง", "มีร้าน", "ที่ไหน", "ชั้น")
        )
        if len(sources) <= 1:
            return asks_in_thai
        return plan.time_minutes is not None or asks_for_shop_list or asks_in_thai

    @staticmethod
    def _format_source_list_response(sources: list[dict[str, Any]], query: str = "") -> str:
        is_thai = MallAnswerAgent._is_thai_query(query)
        lines = ["ร้านที่ตรงกับข้อมูลร้านค้า:"] if is_thai else ["Matching shops in the available shop data:"]
        for source in sources:
            metadata = source.get("metadata") or {}
            shop_name = metadata.get("shop_name", "Unknown shop")
            mall_name = metadata.get("mall_name")
            floor = metadata.get("floor")
            category = metadata.get("category")
            open_time = metadata.get("open_time")
            close_time = metadata.get("close_time")

            details = []
            if mall_name:
                details.append(str(mall_name))
            if floor:
                details.append(f"ชั้น {floor}" if is_thai else f"floor {floor}")
            if category:
                details.append(f"หมวด {category}" if is_thai else str(category))
            if open_time and close_time:
                details.append(f"เปิด {open_time}-{close_time}" if is_thai else f"open {open_time}-{close_time}")

            suffix = f" — {', '.join(details)}" if details else ""
            lines.append(f"- {shop_name}{suffix}")
        return "\n".join(lines)

    @staticmethod
    def _format_single_source_attribute_response(
        query: str,
        sources: list[dict[str, Any]],
    ) -> str | None:
        if len(sources) != 1:
            return None

        text = query.lower()
        metadata = sources[0].get("metadata") or {}
        shop_name = metadata.get("shop_name")
        mall_name = metadata.get("mall_name")
        floor = metadata.get("floor")
        open_time = metadata.get("open_time")
        close_time = metadata.get("close_time")
        is_thai = MallAnswerAgent._is_thai_query(query)

        asks_floor = "floor" in text or "ชั้น" in text
        if asks_floor and shop_name and floor:
            if is_thai:
                return f"{shop_name} อยู่ชั้น {floor} ในข้อมูลร้านค้า"
            return f"{shop_name} is on floor {floor}."

        asks_hours = any(
            term in text
            for term in ("hour", "opening", "open", "close", "กี่โมง", "เปิด", "ปิด")
        )
        if asks_hours and shop_name and open_time and close_time:
            if is_thai:
                details = f" ที่ {mall_name}" if mall_name else ""
                floor_text = f" ชั้น {floor}" if floor else ""
                return f"{shop_name} เปิด {open_time}-{close_time}{details}{floor_text}"
            details = f" at {mall_name}" if mall_name else ""
            floor_text = f", floor {floor}" if floor else ""
            return f"{shop_name} is open from {open_time} to {close_time}{details}{floor_text}."

        return None

    @staticmethod
    def _unavailable_response(query: str) -> str:
        if MallAnswerAgent._is_thai_query(query):
            return "ไม่พบข้อมูลนี้ในข้อมูลร้านค้าที่มี"
        return MallAnswerAgent.UNAVAILABLE_RESPONSE

    def _finish(
        self,
        state: MallChatbotState,
        plan: MallQueryPlan,
        steps: list[dict[str, Any]],
        response: str,
        sources: list[dict[str, Any]],
    ) -> MallChatbotState:
        state["plan"] = asdict(plan)
        state["steps"] = steps
        state["response"] = response
        state["sources"] = sources
        state["context"] = self._resolved_scope(plan)
        state["error"] = None
        return state

    @staticmethod
    def _resolved_scope(plan: MallQueryPlan) -> dict[str, Any]:
        """Carry forward the entity scope a follow-up turn can inherit.

        Only the resolved entity slots are kept (not time/count intent), so the
        next turn refines the same mall/category/floor/shop selection.
        """
        scope = {
            "shop_name": plan.shop_name,
            "mall_name": plan.mall_name,
            "category": plan.category,
            "floor": plan.floor,
            "unsupported_subject": plan.unsupported_subject,
        }
        return {key: value for key, value in scope.items() if value}

    @staticmethod
    def _match_alias(text: str, aliases_by_value: dict[str, tuple[str, ...]]) -> str | None:
        for value, aliases in aliases_by_value.items():
            for alias in aliases:
                if alias in text:
                    return value
        return None

    @staticmethod
    def _extract_floor(text: str) -> str | None:
        match = re.search(r"(?:floor|level|ชั้น)\s*([gm123])\b", text)
        if match:
            return match.group(1).upper()
        if "ชั้นจี" in text:
            return "G"
        if "ชั้นเอ็ม" in text:
            return "M"
        return None

    def _extract_time_filter(self, text: str) -> tuple[int | None, dict[str, Any]]:
        if not any(term in text for term in self.TIME_TERMS):
            return None, {}

        minutes = self._extract_minutes(text)
        if minutes is None:
            return None, {}

        if "after" in text or "หลัง" in text:
            return minutes, {"close_minutes": {"gte": minutes}}
        if "before" in text or "ก่อน" in text:
            return minutes, {"open_minutes": {"lte": minutes}}

        return minutes, self._open_at_filter(minutes)

    @staticmethod
    def _open_at_filter(minutes: int) -> dict[str, Any]:
        return {
            "_or": [
                {
                    "cross_midnight": False,
                    "open_minutes": {"lte": minutes},
                    "close_minutes": {"gte": minutes},
                },
                {
                    "cross_midnight": True,
                    "_or": [
                        {"open_minutes": {"lte": minutes}},
                        {"close_minutes": {"gte": minutes}},
                    ],
                },
            ]
        }

    @staticmethod
    def _extract_minutes(text: str) -> int | None:
        time_match = re.search(r"\b(\d{1,2}):(\d{2})\b", text)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                return hour * 60 + minute

        am_pm_match = re.search(r"\b(\d{1,2})\s*(am|pm)\b", text)
        if am_pm_match:
            hour = int(am_pm_match.group(1))
            suffix = am_pm_match.group(2)
            if 1 <= hour <= 12:
                if suffix == "pm" and hour != 12:
                    hour += 12
                if suffix == "am" and hour == 12:
                    hour = 0
                return hour * 60

        thai_evening_match = re.search(
            r"(\d{1,2}|หนึ่ง|นึง|สอง|สาม|สี่|ห้า)\s*ทุ่ม",
            text,
        )
        if thai_evening_match:
            hour_value = MallAnswerAgent._thai_number_value(thai_evening_match.group(1))
            if hour_value is not None and 1 <= hour_value <= 5:
                return (18 + hour_value) * 60

        thai_early_match = re.search(
            r"ตี\s*(\d{1,2}|หนึ่ง|นึง|สอง|สาม|สี่|ห้า)",
            text,
        )
        if thai_early_match:
            hour_value = MallAnswerAgent._thai_number_value(thai_early_match.group(1))
            if hour_value is not None and 1 <= hour_value <= 5:
                return hour_value * 60

        return None

    @staticmethod
    def _thai_number_value(value: str) -> int | None:
        if value.isdigit():
            return int(value)
        return {
            "หนึ่ง": 1,
            "นึง": 1,
            "สอง": 2,
            "สาม": 3,
            "สี่": 4,
            "ห้า": 5,
        }.get(value)

    def _match_unsupported_subject(self, text: str) -> str | None:
        for term in self.UNSUPPORTED_CATEGORY_TERMS:
            if term in text:
                return term
        return None

    def _is_count_query(self, text: str) -> bool:
        return any(term in text for term in self.COUNT_TERMS)

    def _is_followup(self, text: str, context: dict[str, Any] | None) -> bool:
        """Detect an anaphoric follow-up that should inherit prior scope.

        Only treated as a follow-up when there is prior scope to inherit and the
        query refers back to it ("of those", "them", "these", a bare pronoun).
        """
        if not context:
            return False
        if any(term in text for term in self.FOLLOWUP_TERMS):
            return True
        return bool(self.FOLLOWUP_PATTERN.search(text))

    @staticmethod
    def _has_only_exact_filters(filters: dict[str, Any]) -> bool:
        return all(
            key not in {"_or", "_and"} and not isinstance(value, dict)
            for key, value in filters.items()
        )

    @staticmethod
    def _is_thai_query(query: str) -> bool:
        return bool(re.search(r"[\u0e00-\u0e7f]", query))
