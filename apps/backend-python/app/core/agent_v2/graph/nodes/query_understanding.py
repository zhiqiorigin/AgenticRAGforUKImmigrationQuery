from dataclasses import replace

from langchain_core.messages import HumanMessage

from app.core.agent_v2.contracts import AgentIORecord, QueryPlan, RetrievalPlan, RetrievalTarget
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.fact_extraction import extract_user_facts
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.dynamic_route_planning import DynamicRoutePlanner
from app.core.agent_v2.policies.retrieval_profile import RetrievalProfilePolicy
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.llm.service import LLMService, get_llm_service
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.domain.immigration.categories import (
    detect_intent,
    detect_topic,
    missing_required_facts,
    missing_required_facts_from_facts,
    ranked_topic_candidates,
    retrieval_namespace_for_topic,
)


class QueryUnderstandingNode:
    def __init__(
        self,
        *,
        search_tools: AgentV2SearchTools | None = None,
        rule_tools: AgentV2RuleTools | None = None,
        route_hint_resolver: RAGRouteHintResolver | None = None,
        llm_service: LLMService | None = None,
        namespace_registry: RetrievalNamespaceRegistry | None = None,
    ):
        self.search_tools = search_tools or AgentV2SearchTools()
        self.rule_tools = rule_tools or AgentV2RuleTools()
        self.route_hint_resolver = route_hint_resolver or RAGRouteHintResolver()
        self.llm_service = llm_service or get_llm_service()
        self.namespace_registry = namespace_registry or RetrievalNamespaceRegistry()
        self.dynamic_route_planner = DynamicRoutePlanner(
            llm_service=self.llm_service,
            namespace_registry=self.namespace_registry,
        )
        self.retrieval_profile_policy = RetrievalProfilePolicy()

    @trace_node("query_understanding")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        retry = state.get("retrieval_retry_count", 0) > 0
        if retry and state.get("query_plan") and state.get("evidence_gap"):
            query_plan = state["query_plan"]
            gap = state["evidence_gap"]
            retrieval_plan = RetrievalPlan(
                primary_namespace=gap.allowed_route,
                route_id=gap.allowed_route_id or query_plan.route_id,
                semantic_queries=[gap.retry_query],
                lexical_queries=[state["question"]],
                section_targets=[gap.missing_section] if gap.missing_section else [],
                retrieval_profile=self.retrieval_profile_policy.select(query_plan=query_plan, retry=True),
                fallback_used=True,
                allow_global_fallback=False,
                fallback_reason=gap.reason,
            )
            tool_queue = build_tool_queue(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                retry=True,
                evidence_gap=gap,
            )
            return {
                "retrieval_plan": retrieval_plan,
                "tool_queue": tool_queue,
                "agent_io": [
                    AgentIORecord(
                        agent="policy_evidence_agent",
                        input={
                            "phase": "retrieval_retry_planning",
                            "question": state["question"],
                            "mode": "retrieval_retry",
                            "evidence_gap": {
                                "answer_point_id": gap.answer_point_id,
                                "requirement_text": gap.requirement_text,
                                "missing_section": gap.missing_section,
                                "allowed_route": gap.allowed_route,
                                "allowed_route_id": gap.allowed_route_id,
                                "failure_reason": gap.failure_reason,
                            },
                        },
                        output={
                            "semantic_queries": retrieval_plan.semantic_queries,
                            "section_targets": retrieval_plan.section_targets,
                            "retrieval_profile": (
                                retrieval_plan.retrieval_profile.name
                                if retrieval_plan.retrieval_profile
                                else None
                            ),
                            "fallback_reason": retrieval_plan.fallback_reason,
                        },
                        tool_requests=tool_queue,
                    )
                ],
            }
        query_plan, retrieval_plan, tool_queue = self.plan(
            question=state["question"],
            category=state.get("category"),
            known_facts=state.get("known_facts"),
            prior_intent=state.get("prior_intent"),
            retry=False,
        )
        if query_plan.category is None and not state.get("category"):
            dynamic = await self.dynamic_route_planner.plan(question=state["question"])
            missing_facts = list(query_plan.missing_facts)
            if dynamic.requires_clarification:
                clarification = dynamic.clarification_question or "Which UK immigration route are you asking about?"
                if clarification not in missing_facts:
                    missing_facts.append(clarification)
            query_plan = replace(
                query_plan,
                category=dynamic.category,
                route_id=query_plan.route_id,
                route_namespace=dynamic.namespace,
                missing_facts=missing_facts,
                required_facts=missing_facts,
                requires_clarification=dynamic.requires_clarification,
                route_confidence=dynamic.confidence,
                decision_source="model",
                retrieval_targets=self._build_retrieval_targets(
                    question=state["question"],
                    category=dynamic.category,
                    route_id=query_plan.route_id,
                    facts=query_plan.facts,
                    intent=query_plan.intent,
                ),
            )
            retrieval_plan = self._build_retrieval_plan(
                question=state["question"],
                query_plan=query_plan,
                retry=False,
            )
            tool_queue = build_tool_queue(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                retry=False,
            )
        update = {
            "query_plan": query_plan,
            "retrieval_plan": retrieval_plan,
            "tool_queue": tool_queue,
            "messages": [HumanMessage(content=state["question"], id="current-user-question")],
            "agent_io": [
                AgentIORecord(
                    agent="policy_evidence_agent",
                    input={
                        "phase": "query_understanding",
                        "question": state["question"],
                        "category_hint": state.get("category"),
                        "known_fact_keys": sorted((state.get("known_facts") or {}).keys()),
                        "prior_intent": state.get("prior_intent"),
                    },
                    output={
                        "intent": query_plan.intent,
                        "intent_summary": query_plan.intent_summary,
                        "category": query_plan.category,
                        "route_id": query_plan.route_id,
                        "requires_clarification": query_plan.requires_clarification,
                        "missing_facts": query_plan.missing_facts,
                        "answer_point_ids": [point.id for point in query_plan.answer_points],
                        "retrieval_targets": [
                            {
                                "query": target.query,
                                "namespace": target.namespace,
                                "route_id": target.route_id,
                                "purpose": target.purpose,
                                "required": target.required,
                            }
                            for target in query_plan.retrieval_targets
                        ],
                        "retrieval_profile": (
                            retrieval_plan.retrieval_profile.name
                            if retrieval_plan.retrieval_profile
                            else None
                        ),
                    },
                    tool_requests=tool_queue,
                )
            ],
        }
        if state.get("scope_decision") is not None:
            update["scope_decision"] = replace(
                state["scope_decision"],
                route_id=query_plan.route_id,
                intent=query_plan.intent,
                required_facts=list(query_plan.required_facts),
                next_action="clarify" if query_plan.requires_clarification else "continue",
                reason_code=(
                    "required_user_facts_missing"
                    if query_plan.requires_clarification
                    else "uk_immigration_request"
                ),
            )
        return update

    def plan(
        self,
        *,
        question: str,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        retry: bool = False,
    ) -> tuple[QueryPlan, RetrievalPlan, list[dict]]:
        query_plan = self._build_query_plan(
            question=question,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
        )
        retrieval_plan = self._build_retrieval_plan(question=question, query_plan=query_plan, retry=retry)
        return query_plan, retrieval_plan, build_tool_queue(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            retry=retry,
        )

    def _build_query_plan(
        self,
        *,
        question: str,
        category: str | None,
        known_facts: dict | None,
        prior_intent: str | None,
    ) -> QueryPlan:
        route_hint = self.route_hint_resolver.resolve(question)
        intent_route_id = self._intent_route_id(question)
        intent_category = self._intent_category(question)
        route_hint_overrides_category = self._route_hint_overrides_category(
            question=question,
            category=category,
            route_hint_category=route_hint.category,
            route_hint_namespace=route_hint.namespace,
        )
        selected_topic_slug = (
            intent_category or route_hint.category
            if route_hint_overrides_category
            else intent_category or category or route_hint.category or detect_topic(question)
        )
        intent = prior_intent or self._detect_intent(question)
        facts = {**(known_facts or {}), **extract_user_facts(question, selected_topic_slug)}
        if selected_topic_slug and (known_facts or prior_intent):
            missing_facts = missing_required_facts_from_facts(
                category=selected_topic_slug,
                intent=intent,
                facts=facts,
            )
        else:
            missing_facts = missing_required_facts(question, selected_topic_slug) if selected_topic_slug else []
        ranked_topic_slugs = ranked_topic_candidates(question, limit=3)
        alternate_topic_slugs = [item for item in ranked_topic_slugs if item != selected_topic_slug][:2]
        route_id = intent_route_id or route_hint.namespace
        if intent_route_id:
            route_confidence, decision_source = "high", "intent_frame"
        elif route_hint_overrides_category:
            route_confidence, decision_source = "high", "route_hint_overrides_caller"
        elif category:
            route_confidence, decision_source = "high", "caller"
        elif route_hint.category or route_hint.namespace:
            route_confidence, decision_source = "high", "route_hint"
        elif selected_topic_slug and len(ranked_topic_slugs) == 1:
            route_confidence, decision_source = "low", "taxonomy"
        else:
            route_confidence, decision_source = "low", "unresolved"
        mentioned_entities = self._mentioned_entities(question)
        intent_summary = self._intent_summary(
            question=question,
            intent=intent,
            mentioned_entities=mentioned_entities,
        )
        retrieval_targets = self._build_retrieval_targets(
            question=question,
            category=selected_topic_slug,
            route_id=route_id,
            facts=facts,
            intent=intent,
        )
        return QueryPlan(
            category=selected_topic_slug,
            intent=intent,
            route=intent_route_id or route_hint.namespace,
            route_id=route_id,
            route_namespace=self.namespace_registry.normalize(intent_route_id or route_hint.namespace),
            facts=facts,
            missing_facts=missing_facts,
            requires_clarification=bool(missing_facts),
            risk_level=self._risk_level(intent=intent, missing_facts=missing_facts),
            avoid_topics=self._avoid_topics(question),
            alternate_categories=alternate_topic_slugs,
            required_facts=missing_facts,
            answer_points=build_answer_points(
                question=question,
                intent=intent,
                missing_facts=missing_facts,
            ),
            mentioned_entities=mentioned_entities,
            retrieval_targets=retrieval_targets,
            intent_summary=intent_summary,
            route_confidence=route_confidence,
            decision_source=decision_source,
        )

    def _build_retrieval_plan(self, *, question: str, query_plan: QueryPlan, retry: bool) -> RetrievalPlan:
        rewritten = self._rewrite_query(question=question, query_plan=query_plan)
        if self._should_use_rewrite_tool(question=question, rewritten=rewritten):
            semantic_queries = [rewritten, question]
        else:
            semantic_queries = [question]
        topic_namespace = retrieval_namespace_for_topic(query_plan.topic_slug)
        primary_namespace = self.namespace_registry.primary(
            route_namespace=query_plan.route_namespace,
            category_namespace=topic_namespace,
        )
        alternate_namespaces = self.namespace_registry.alternates(
            [
                topic_namespace,
                *[retrieval_namespace_for_topic(topic_slug) for topic_slug in query_plan.alternate_categories],
            ],
            primary=primary_namespace,
        )
        return RetrievalPlan(
            primary_namespace=primary_namespace,
            route_id=query_plan.route_id,
            alternate_namespaces=alternate_namespaces,
            semantic_queries=semantic_queries,
            lexical_queries=[question],
            targets=query_plan.retrieval_targets,
            section_targets=[],
            retrieval_profile=self.retrieval_profile_policy.select(query_plan=query_plan, retry=retry),
            fallback_used=retry,
            allow_global_fallback=not retry and primary_namespace is not None,
            fallback_reason="scoped_evidence_insufficient" if retry else None,
        )

    def _build_retrieval_targets(
        self,
        *,
        question: str,
        category: str | None,
        route_id: str | None,
        facts: dict,
        intent: str,
    ) -> list[RetrievalTarget]:
        normalized = question.lower()
        if self._is_dependant_identity_question(normalized):
            dependant_route_id = self._dependant_identity_route_id(normalized) or route_id
            dependant_namespace = self._dependant_identity_namespace(
                normalized=normalized,
                category=category,
                route_id=dependant_route_id,
            )
            route_name = self._dependant_identity_route_name(normalized) or "visa"
            return [
                RetrievalTarget(
                    query=(
                        f"{route_name} your partner and children proving their identity "
                        "biometric information UKVCAS ID Check app passport fingerprints photo"
                    ),
                    namespace=dependant_namespace,
                    route_id=dependant_route_id,
                    purpose="primary_answer",
                )
            ]
        if "child student" in normalized or "child study visa" in normalized:
            return [
                RetrievalTarget(
                    query="Child Student visa what you can and cannot do work part-time during term up to 10 hours full-time vacations",
                    namespace="student-visas",
                    route_id="child-study-visa",
                    purpose="primary_answer",
                )
            ]
        if (
            ("student visa" in normalized or route_id in {"student-visa", "student-visa/family-members"})
            and any(term in normalized for term in ["dependant", "dependent", "partner", "child"])
            and any(term in normalized for term in ["money", "funds", "financial", "london", "845", "680"])
        ):
            return [
                RetrievalTarget(
                    query="Student visa your partner and children money dependants London 845 a month outside London 680",
                    namespace="student-visas",
                    route_id="student-visa",
                    purpose="primary_answer",
                )
            ]
        if route_id == "british-national-overseas-bno-visa" and any(
            term in normalized for term in ["work", "study", "benefit", "benefits", "public funds"]
        ):
            return [
                RetrievalTarget(
                    query="British National Overseas visa what you can and cannot do work study benefits public funds",
                    namespace="commonwealth-british-nationals-overseas",
                    route_id="british-national-overseas-bno-visa",
                    purpose="primary_answer",
                )
            ]
        if route_id == "family-permit":
            return [
                RetrievalTarget(
                    query="EU Settlement Scheme family permit free to apply outside the UK",
                    namespace="eu-eea-swiss",
                    route_id="family-permit",
                    purpose="primary_answer",
                )
            ]
        if route_id == "eta" and any(term in normalized for term in ["child", "children", "baby", "family"]):
            return [
                RetrievalTarget(
                    query="Electronic travel authorisation ETA children babies need their own ETA apply for someone else",
                    namespace="arriving-in-the-uk",
                    route_id="eta",
                    purpose="primary_answer",
                )
            ]
        if route_id == "uk-family-visa" and any(
            term in normalized for term in ["minimum income", "income requirement", "financial requirement"]
        ):
            return [
                RetrievalTarget(
                    query="Family visa proof of income partner minimum income combined income at least 29000 a year",
                    namespace="family-visas",
                    route_id="uk-family-visa",
                    purpose="primary_answer",
                )
            ]
        if route_id == "uk-family-visa" and any(
            term in normalized for term in ["income", "minimum income", "financial requirement", "normally require"]
        ):
            return [
                RetrievalTarget(
                    query="Family visa financial requirements applying as a partner or spouse minimum income 29000",
                    namespace="family-visas",
                    route_id="uk-family-visa",
                    purpose="primary_answer",
                )
            ]
        if route_id == "uk-family-visa" and any(term in normalized for term in ["spouse", "partner"]) and any(
            term in normalized for term in ["more than 6 months", "live with", "live together", "permanently"]
        ):
            return [
                RetrievalTarget(
                    query="Family visas apply extend or switch overview live with spouse partner in the UK for more than 6 months",
                    namespace="family-visas",
                    route_id="uk-family-visa",
                    purpose="primary_answer",
                )
            ]
        if route_id == "settled-status-eu-citizens-families" and "pre-settled" in normalized:
            return [
                RetrievalTarget(
                    query="EU Settlement Scheme pre-settled status applying for settled status deadline does not apply free to apply",
                    namespace="eu-eea-swiss",
                    route_id="settled-status-eu-citizens-families",
                    purpose="primary_answer",
                )
            ]
        if route_id == "indefinite-leave-to-remain-family":
            return [
                RetrievalTarget(
                    query="Indefinite leave to remain if you have family in the UK fee biometric information decision within 6 months",
                    namespace="settle-in-the-uk",
                    route_id="indefinite-leave-to-remain-family",
                    purpose="primary_answer",
                )
            ]
        if route_id in {"view-prove-immigration-status", "biometric-residence-permits"}:
            return [
                RetrievalTarget(
                    query="eVisa view and prove immigration status share code biometric residence permit expired BRP",
                    namespace="what-you-need-to-do",
                    route_id=route_id,
                    purpose="primary_answer",
                )
            ]
        if route_id == "asylum-support":
            return [
                RetrievalTarget(
                    query="asylum support dependants financial support accommodation while asylum claim considered",
                    namespace="asylum",
                    route_id="asylum-support",
                    purpose="primary_answer",
                )
            ]
        if route_id == "claim-asylum" and any(term in normalized for term in ["partner", "children", "dependant", "dependent"]):
            return [
                RetrievalTarget(
                    query="Claim asylum in the UK eligibility partner children dependants included in application",
                    namespace="asylum",
                    route_id="claim-asylum",
                    purpose="primary_answer",
                )
            ]
        if route_id == "claim-asylum":
            return [
                RetrievalTarget(
                    query=(
                        "Claim asylum in the UK overview eligibility screening interview "
                        "identity documents evidence"
                    ),
                    namespace="asylum",
                    route_id="claim-asylum",
                    purpose="primary_answer",
                )
            ]
        if self._is_transit_question(normalized):
            return [
                RetrievalTarget(
                    query="Visa to pass through the UK in transit changing flights Standard Visitor visa",
                    namespace="arriving-in-the-uk",
                    route_id="transit-visa",
                    purpose="primary_answer",
                )
            ]
        if self._is_right_to_work_check_question(normalized):
            return [
                RetrievalTarget(
                    query="Prove your right to work to an employer share code eVisa online immigration status",
                    namespace="what-you-need-to-do",
                    route_id="prove-right-to-work",
                    purpose="primary_answer",
                ),
                RetrievalTarget(
                    query="Checking a job applicant's right to work if they cannot show documents Home Office Employer Checking Service",
                    namespace="what-you-need-to-do",
                    route_id="check-job-applicant-right-to-work",
                    purpose="source_context",
                    required=False,
                ),
            ]
        if self._is_temporary_work_routes_question(normalized):
            return [
                RetrievalTarget(
                    query="Temporary Work visa extend your visa biometric information supporting documents fingerprints photo",
                    namespace="work-visas",
                    route_id=None,
                    purpose="primary_answer",
                ),
                RetrievalTarget(
                    query="Temporary Work visa apply from outside the UK application timing decision supporting documents",
                    namespace="work-visas",
                    route_id=None,
                    purpose="source_context",
                    required=False,
                ),
            ]
        if "skilled worker" in normalized and any(
            marker in normalized for marker in ["switch", "switching", "standard visitor", "visit visa"]
        ):
            return [
                RetrievalTarget(
                    query="Skilled Worker visa switch to this visa cannot apply if in the UK on a visit visa",
                    namespace="work-visas",
                    route_id="skilled-worker-visa",
                    purpose="primary_answer",
                )
            ]
        if "skilled worker" in normalized and any(
            marker in normalized for marker in ["sponsor", "certificate of sponsorship", "job offer"]
        ):
            return [
                RetrievalTarget(
                    query="Skilled Worker visa eligibility approved UK employer certificate of sponsorship",
                    namespace="work-visas",
                    route_id="skilled-worker-visa",
                    purpose="primary_answer",
                )
            ]
        if (
            "skilled worker" in normalized
            and facts.get("route_comparison") == "family_visa"
            and facts.get("relationship") == "partner"
        ):
            return [
                RetrievalTarget(
                    query="Skilled Worker visa partner children dependants visa fee not family visa route",
                    namespace="work-visas",
                    route_id="skilled-worker-visa",
                    purpose="primary_answer",
                ),
                RetrievalTarget(
                    query="Home Office immigration nationality fees Skilled Worker dependant partner application fee",
                    namespace="work-visas",
                    route_id="skilled-worker-visa",
                    purpose="fee_reference",
                    required=False,
                ),
            ]
        if intent == "fees" and route_id:
            return [
                RetrievalTarget(
                    query=self._fee_retrieval_query(question=question, category=category, route_id=route_id),
                    namespace=category,
                    route_id=self._tool_route_id(route_id),
                    purpose="primary_answer",
                )
            ]
        if route_id == "healthcare-immigration-application" or facts.get("fee_kind") == "health_surcharge":
            return [
                RetrievalTarget(
                    query="Immigration health surcharge Student visa how much pay healthcare surcharge per year",
                    namespace="what-you-need-to-do",
                    route_id="healthcare-immigration-application",
                    purpose="primary_answer",
                )
            ]
        if route_id == "standard-visitor" and any(
            term in normalized
            for term in ["business", "meeting", "meetings", "interview", "interviews", "contract negotiation", "contract negotiations"]
        ):
            return [
                RetrievalTarget(
                    query="Standard Visitor visa visit on business attend interviews meetings conferences seminars contract negotiations permitted business activities",
                    namespace="tourist-short-stay-visas",
                    route_id="standard-visitor",
                    purpose="primary_answer",
                )
            ]
        if route_id == "standard-visitor" and any(
            term in normalized for term in ["holiday", "tourism", "tourist", "see friends", "visit friends", "see family", "visit family"]
        ):
            return []
        if (route_id in {"student-visas", "student-visa"} or "student visa" in normalized) and "work" in normalized:
            return [
                RetrievalTarget(
                    query="Student visa what you can and cannot do work during term time",
                    namespace="student-visas",
                    route_id="student-visa",
                    purpose="primary_answer",
                )
            ]
        if (
            route_id == "british-national-overseas-bno-visa"
            and any(term in normalized for term in ["settlement", "settle"])
        ):
            return [
                RetrievalTarget(
                    query="British National Overseas visa settle in the UK after 5 years settlement",
                    namespace="commonwealth-british-nationals-overseas",
                    route_id="british-national-overseas-bno-visa",
                    purpose="primary_answer",
                )
            ]
        if "egate" in normalized or "egates" in normalized:
            return [
                RetrievalTarget(
                    query="UK border control eGates who can use eGates passport eligibility",
                    namespace="arriving-in-the-uk",
                    route_id="uk-border-control",
                    purpose="primary_answer",
                )
            ]
        if any(term in normalized for term in ["border control", "passport control"]):
            return [
                RetrievalTarget(
                    query="UK border control documents passport identity document visa if needed at border control",
                    namespace="arriving-in-the-uk",
                    route_id="uk-border-control",
                    purpose="primary_answer",
                )
            ]
        if "lost" in normalized and "passport" in normalized and any(term in normalized for term in ["enter", "travel"]):
            return [
                RetrievalTarget(
                    query="UK border control lost passport before travel passport travel document carrier may not let you travel",
                    namespace="arriving-in-the-uk",
                    route_id="uk-border-control",
                    purpose="primary_answer",
                )
            ]
        if "right of abode" in normalized:
            return [
                RetrievalTarget(
                    query="Right of abode certificate of entitlement live or work in the UK Commonwealth citizen",
                    namespace="commonwealth-british-nationals-overseas",
                    route_id="right-of-abode",
                    purpose="primary_answer",
                )
            ]
        if category is None:
            return []
        rewritten = self._rewrite_query(
            question=question,
            query_plan=QueryPlan(category=category, intent=intent, route_id=route_id, facts=facts),
        )
        if rewritten == question:
            return []
        return [
            RetrievalTarget(
                query=rewritten,
                namespace=retrieval_namespace_for_topic(category),
                route_id=route_id,
                purpose="primary_answer",
            )
        ]

    def _should_use_rewrite_tool(self, *, question: str, rewritten: str) -> bool:
        return rewritten.strip().lower() != question.strip().lower()

    def _fee_retrieval_query(self, *, question: str, category: str | None, route_id: str | None) -> str:
        normalized = question.lower()
        if route_id == "family-permit":
            return "EU Settlement Scheme family permit free to apply permit fee"
        if route_id == "student-visa":
            return "Student visa your partner and children money dependants London 845 a month outside London 680"
        if route_id == "uk-family-visa":
            return "Family visa fee cost outside UK inside UK dependant each person"
        if route_id == "standard-visitor":
            return "Standard Visitor visit as an academic more than 6 months costs 234 fee"
        if route_id == "transfer-visa":
            return "Transfer your visa from your passport replace your visa vignette costs 154 fee"
        if route_id in {"uk-expansion-worker-visa", "high-potential-individual-visa"}:
            return f"{route_id.replace('-', ' ')} how much it costs money to support yourself 1270"
        if "indefinite leave to remain" in normalized or category == "settle-in-the-uk":
            route_words = route_id.replace("-", " ") if route_id else "indefinite leave to remain"
            return f"{route_words} fees and how long it takes costs 3226 each person application fee"
        return f"{question} fee cost how much application fee"

    def _tool_route_id(self, route_id: str | None) -> str | None:
        if route_id == "student-visa/family-members":
            return "student-visa"
        return route_id

    def _rewrite_query(self, *, question: str, query_plan: QueryPlan) -> str:
        normalized = question.lower()
        if self._is_dependant_identity_question(normalized):
            route_name = self._dependant_identity_route_name(normalized) or "visa"
            return (
                f"{route_name} your partner and children proving their identity "
                "biometric information UKVCAS ID Check app passport fingerprints photo"
            )
        if query_plan.route_id == "transit-visa" or self._is_transit_question(normalized):
            return "Visa to pass through the UK in transit changing flights Standard Visitor visa"
        if query_plan.category == "immigration-appeals" and ("appeal" in normalized or "refus" in normalized):
            return "Appeal against a visa or immigration decision legal right to appeal decision letter"
        if query_plan.category == "work-visas" and "global talent" in normalized:
            return "Global Talent visa no job offer no employer sponsor eligibility"
        if query_plan.route_id == "skilled-worker-visa" and "switch" in normalized and any(
            term in normalized for term in ["visitor", "visit visa", "standard visitor"]
        ):
            return "Skilled Worker visa switch to this visa cannot apply if in the UK on a visit visa"
        if query_plan.route_id == "skilled-worker-visa" and any(
            term in normalized for term in ["sponsor", "certificate of sponsorship", "job offer"]
        ):
            return "Skilled Worker visa eligibility approved UK employer certificate of sponsorship"
        if (
            query_plan.category == "work-visas"
            and query_plan.facts.get("route_comparison") == "family_visa"
            and query_plan.facts.get("relationship") == "partner"
        ):
            return "Skilled Worker visa partner children dependants visa fee not family visa route"
        if query_plan.route_id == "skilled-worker-visa" and any(
            term in normalized for term in ["partner", "dependant", "dependent", "children"]
        ):
            return "Skilled Worker visa your partner and children dependants eligibility"
        if query_plan.route_id == "skilled-worker-visa" and "salary" in normalized:
            return "Skilled Worker visa your job salary requirements going rate occupation code"
        if query_plan.route_id == "graduate-visa":
            return "Graduate visa successfully completed a UK course Student visa eligibility"
        if query_plan.route_id == "child-study-visa":
            return "Child Student visa what you can and cannot do work part-time during term up to 10 hours full-time vacations"
        if query_plan.route_id == "student-visa/family-members":
            return "Student visa your partner and children money dependants London 845 a month outside London 680"
        if query_plan.route_id == "ancestry-visa":
            return "UK Ancestry visa eligibility grandparent born in the UK Commonwealth citizen"
        if query_plan.route_id == "right-of-abode":
            return "Right of abode certificate of entitlement Commonwealth citizen eligibility"
        if query_plan.route_id == "british-national-overseas-bno-visa" and any(
            term in normalized for term in ["work", "study", "benefit", "benefits", "public funds"]
        ):
            return "British National Overseas visa what you can and cannot do work study benefits public funds"
        if query_plan.route_id == "uk-border-control" and "egate" in normalized:
            return "UK border control eGates who can use eGates passport eligibility"
        if query_plan.route_id == "uk-border-control" and any(
            term in normalized for term in ["document", "documents", "passport", "identity document"]
        ):
            return "UK border control documents passport identity document visa if needed"
        if query_plan.route_id == "standard-visitor" and any(
            term in normalized
            for term in ["business", "meeting", "meetings", "interview", "interviews", "contract negotiation", "contract negotiations"]
        ):
            return "Standard Visitor visa visit on business attend interviews meetings conferences seminars contract negotiations permitted business activities"
        if query_plan.route_id == "standard-visitor" and any(
            term in normalized for term in ["holiday", "tourism", "tourist", "see friends", "visit friends", "see family", "visit family"]
        ):
            return "Standard Visitor visa visit the UK for a holiday tourism see family or friends eligibility"
        if query_plan.route_id == "standard-visitor" and any(term in normalized for term in ["work", "paid", "unpaid", "company"]):
            return "Standard Visitor visa cannot do paid or unpaid work for a UK company permitted activities"
        if query_plan.route_id == "ask-for-a-visa-administrative-review":
            return "Ask for a visa administrative review if visa application refused decision"
        if query_plan.route_id == "family-permit":
            return "EU Settlement Scheme family permit free to apply outside the UK"
        if query_plan.route_id == "eta" and any(term in normalized for term in ["child", "children", "baby", "family"]):
            return "Electronic travel authorisation ETA children babies need their own ETA apply for someone else"
        if query_plan.route_id == "uk-family-visa" and any(
            term in normalized for term in ["minimum income", "income requirement", "financial requirement"]
        ):
            return "Family visa proof of income partner minimum income combined income at least 29000 a year"
        if query_plan.route_id == "uk-family-visa" and any(
            term in normalized for term in ["income", "minimum income", "financial requirement", "normally require"]
        ):
            return "Family visa financial requirements applying as a partner or spouse minimum income 29000"
        if query_plan.route_id == "uk-family-visa" and any(term in normalized for term in ["spouse", "partner"]) and any(
            term in normalized for term in ["more than 6 months", "live with", "live together", "permanently"]
        ):
            return "Family visas apply extend or switch overview live with partner spouse in the UK for more than 6 months"
        if query_plan.route_id == "settled-status-eu-citizens-families" and "pre-settled" in normalized:
            return "EU Settlement Scheme pre-settled status applying for settled status deadline does not apply free to apply"
        if query_plan.route_id == "indefinite-leave-to-remain-family":
            return "Indefinite leave to remain if you have family in the UK fee biometric information decision within 6 months"
        if query_plan.route_id in {"view-prove-immigration-status", "biometric-residence-permits"}:
            return "eVisa view and prove immigration status share code biometric residence permit expired BRP"
        if query_plan.route_id == "asylum-support":
            return "asylum support dependants financial support accommodation while asylum claim considered"
        if query_plan.route_id == "claim-asylum" and any(term in normalized for term in ["partner", "children", "dependant", "dependent"]):
            return "Claim asylum in the UK eligibility partner children dependants included in application"
        if query_plan.route_id == "claim-asylum":
            return "Claim asylum in the UK overview eligibility screening interview identity documents evidence"
        if self._is_right_to_work_check_question(normalized):
            return "Prove your right to work to an employer share code eVisa online immigration status Home Office Employer Checking Service"
        if self._is_temporary_work_routes_question(normalized):
            return "Temporary Work visa biometric information supporting documents application timing extend switch apply from outside the UK"
        if query_plan.route_id == "healthcare-immigration-application" or query_plan.facts.get("fee_kind") == "health_surcharge":
            return "Immigration health surcharge Student visa how much pay healthcare surcharge per year"
        if (query_plan.route_id in {"student-visas", "student-visa"} or "student visa" in normalized) and "work" in normalized:
            return "Student visa what you can and cannot do work during term time"
        if query_plan.route_id == "british-national-overseas-bno-visa" and any(
            term in normalized for term in ["settlement", "settle"]
        ):
            return "British National Overseas visa settle in the UK after 5 years settlement"
        if query_plan.route_id == "bringing-goods-into-uk-personal-use":
            return "Bringing goods into the UK customs declare cash belongings personal use"
        if query_plan.category == "settle-in-the-uk" and query_plan.intent == "fees":
            return "Indefinite leave to remain fee Home Office immigration nationality fees"
        if query_plan.category == "work-visas" and "skilled worker" in normalized and query_plan.intent == "documents":
            return "What documents must I provide for a Skilled Worker visa?"
        if query_plan.category == "tourist-short-stay-visas" and "standard visitor" in normalized and "study" in normalized:
            return "What study is allowed as a Standard Visitor in the UK?"
        if query_plan.category == "what-you-need-to-do" and "right to rent" in normalized:
            return "Prove your right to rent in England to a landlord share code GOV.UK"
        if query_plan.category == "ukrainian-nationals" and ("homes for ukraine" in normalized or "ukrainian" in normalized):
            return "Homes for Ukraine Sponsorship Scheme apply Ukrainian national come to the UK"
        return question

    def _intent_route_id(self, question: str) -> str | None:
        normalized = question.lower()
        dependant_identity_route = self._dependant_identity_route_id(normalized)
        if dependant_identity_route:
            return dependant_identity_route
        if self._is_transit_question(normalized):
            return "transit-visa"
        if "child student" in normalized or "child study visa" in normalized:
            return "child-study-visa"
        if any(term in normalized for term in ["student dependant", "student dependent", "student visa dependant", "student visa dependent"]) or (
            "student visa" in normalized
            and any(term in normalized for term in ["dependant", "dependent", "partner", "child"])
        ):
            return "student-visa"
        if "graduate visa" in normalized or "graduate route" in normalized:
            return "graduate-visa"
        if any(term in normalized for term in ["bno", "bn(o)", "british national overseas"]):
            return "british-national-overseas-bno-visa"
        if any(term in normalized for term in ["eu settlement scheme family permit", "family permit"]):
            return "family-permit"
        if "pre-settled" in normalized or "settled status" in normalized:
            return "settled-status-eu-citizens-families"
        if any(term in normalized for term in ["family-based indefinite leave to remain", "indefinite leave to remain family", "family ilr"]):
            return "indefinite-leave-to-remain-family"
        if "indefinite leave to remain" in normalized:
            ilr_route = self._ilr_fee_route_id(normalized)
            if ilr_route:
                return ilr_route
        if any(term in normalized for term in ["transfer your visa", "replace your visa", "vignette"]):
            return "transfer-visa"
        if "academic" in normalized and any(term in normalized for term in ["more than 6 months", "12 months"]):
            return "standard-visitor"
        if "global talent" in normalized:
            return "global-talent"
        if "uk expansion worker" in normalized:
            return "uk-expansion-worker-visa"
        if any(term in normalized for term in ["high potential individual", "hpi visa", "hpi"]):
            return "high-potential-individual-visa"
        if any(term in normalized for term in ["immigration health surcharge", "health surcharge", "ihs"]):
            return "healthcare-immigration-application"
        if any(term in normalized for term in ["evisa", "share code", "prove immigration status"]):
            return "view-prove-immigration-status"
        if self._is_right_to_work_check_question(normalized):
            return "prove-right-to-work"
        if any(term in normalized for term in ["brp", "biometric residence permit"]):
            return "biometric-residence-permits"
        if "asylum" in normalized and any(term in normalized for term in ["include", "claim"]) and any(
            term in normalized for term in ["partner", "children", "child", "dependant", "dependent"]
        ):
            return "claim-asylum"
        if "asylum support" in normalized or (
            "asylum" in normalized
            and any(term in normalized for term in ["dependant", "dependent", "partner", "children", "child", "family"])
        ):
            return "asylum-support"
        if "asylum" in normalized:
            return "claim-asylum"
        if any(term in normalized for term in ["business meeting", "business meetings", "contract negotiation", "contract negotiations", "interview", "interviews"]):
            return "standard-visitor"
        return None

    def _intent_category(self, question: str) -> str | None:
        normalized = question.lower()
        if self._dependant_identity_route_id(normalized):
            return "work-visas"
        if self._is_transit_question(normalized):
            return "arriving-in-the-uk"
        if "child student" in normalized or "child study visa" in normalized:
            return "student-visas"
        if any(term in normalized for term in ["student dependant", "student dependent", "student visa dependant", "student visa dependent"]) or (
            "student visa" in normalized
            and any(term in normalized for term in ["dependant", "dependent", "partner", "child"])
        ):
            return "student-visas"
        if "graduate visa" in normalized or "graduate route" in normalized:
            return "student-visas"
        if any(term in normalized for term in ["bno", "bn(o)", "british national overseas"]):
            return "commonwealth-british-nationals-overseas"
        if any(term in normalized for term in ["eu settlement scheme family permit", "family permit", "pre-settled", "settled status"]):
            return "eu-eea-swiss"
        if any(term in normalized for term in ["family-based indefinite leave to remain", "indefinite leave to remain family", "family ilr"]):
            return "settle-in-the-uk"
        if "indefinite leave to remain" in normalized:
            return "settle-in-the-uk"
        if any(term in normalized for term in ["immigration health surcharge", "health surcharge", "ihs"]):
            return "what-you-need-to-do"
        if any(term in normalized for term in ["transfer your visa", "replace your visa", "vignette"]):
            return "what-you-need-to-do"
        if "academic" in normalized and any(term in normalized for term in ["more than 6 months", "12 months"]):
            return "tourist-short-stay-visas"
        if any(term in normalized for term in ["evisa", "share code", "prove immigration status", "brp", "biometric residence permit"]):
            return "what-you-need-to-do"
        if self._is_right_to_work_check_question(normalized):
            return "what-you-need-to-do"
        if self._is_temporary_work_routes_question(normalized):
            return "work-visas"
        if "family visa" in normalized:
            return "family-visas"
        if "skilled worker" in normalized:
            return "work-visas"
        if "student visa" in normalized:
            return "student-visas"
        if "asylum" in normalized:
            return "asylum"
        if "asylum support" in normalized or (
            "asylum" in normalized
            and any(term in normalized for term in ["dependant", "dependent", "partner", "children", "child", "family"])
        ):
            return "asylum"
        if any(term in normalized for term in ["business meeting", "business meetings", "contract negotiation", "contract negotiations", "interview", "interviews"]):
            return "tourist-short-stay-visas"
        return None

    def _ilr_fee_route_id(self, normalized_question: str) -> str | None:
        route_markers = [
            (
                "indefinite-leave-to-remain-tier-2-t2-skilled-worker-visa",
                ["skilled worker", "health and care worker", "tier 2", "t2"],
            ),
            ("apply-indefinite-leave-to-remain-armed-forces", ["armed forces"]),
            (
                "indefinite-leave-to-remain-business-investor-global-talent",
                ["business, investor or talent", "business investor", "investor or talent"],
            ),
            ("indefinite-leave-to-remain-scale-up-worker-visa", ["scale-up worker", "scale up worker"]),
            ("indefinite-leave-to-remain-innovator-founder-visa", ["innovator founder", "innovator visa"]),
            ("indefinite-leave-to-remain-domestic-violence-abuse", ["domestic violence", "domestic abuse"]),
            ("turkish-worker-business-person-settlement", ["turkish worker", "businessperson"]),
            ("ancestry-visa", ["uk ancestry", "ancestry visa"]),
            (
                "indefinite-leave-to-remain-if-you-represent-an-overseas-business",
                ["represent an overseas business", "overseas business"],
            ),
        ]
        for route_id, markers in route_markers:
            if any(marker in normalized_question for marker in markers):
                return route_id
        return None

    def _is_transit_question(self, normalized_question: str) -> bool:
        return any(
            marker in normalized_question
            for marker in [
                "change flights",
                "changing flights",
                "connecting flight",
                "pass through the uk",
                "transit",
                "transiting",
            ]
        )

    def _is_right_to_work_check_question(self, normalized_question: str) -> bool:
        return any(
            marker in normalized_question
            for marker in [
                "right to work",
                "right-to-work",
                "job applicant's right to work",
                "job applicants right to work",
                "employer checking service",
            ]
        )

    def _is_temporary_work_routes_question(self, normalized_question: str) -> bool:
        return "temporary work routes" in normalized_question or (
            "temporary work" in normalized_question
            and any(
                marker in normalized_question
                for marker in ["biometric", "identity proof", "supporting documents", "extend", "extension", "switch"]
            )
        )

    def _is_dependant_identity_question(self, normalized_question: str) -> bool:
        has_dependant_actor = any(
            marker in normalized_question
            for marker in ["dependant", "dependent", "partner", "children", "child"]
        )
        has_identity_task = any(
            marker in normalized_question
            for marker in [
                "prove their identity",
                "prove your identity",
                "prove identity",
                "identity proof",
                "proving their identity",
                "biometric",
                "fingerprints",
                "photo",
                "id check",
                "ukvcas",
            ]
        )
        return has_dependant_actor and has_identity_task

    def _dependant_identity_route_id(self, normalized_question: str) -> str | None:
        route_markers = [
            ("uk-expansion-worker-visa", ["uk expansion worker", "expansion worker"]),
            ("religious-worker-visa", ["religious worker"]),
            ("international-sportsperson-visa", ["international sportsperson", "sportsperson"]),
            ("scale-up-worker-visa", ["scale-up worker", "scale up worker", "scale-up"]),
            ("turkish-worker-visa", ["turkish worker"]),
            ("high-potential-individual-visa", ["high potential individual", "hpi visa", "hpi"]),
            ("skilled-worker-visa", ["skilled worker"]),
            ("innovator-founder-visa", ["innovator founder"]),
            ("global-talent", ["global talent"]),
        ]
        for route_id, markers in route_markers:
            if any(marker in normalized_question for marker in markers):
                return route_id
        return None

    def _dependant_identity_route_name(self, normalized_question: str) -> str | None:
        route_names = [
            ("UK Expansion Worker visa", ["uk expansion worker", "expansion worker"]),
            ("Religious Worker visa", ["religious worker"]),
            ("International Sportsperson visa", ["international sportsperson", "sportsperson"]),
            ("Scale-up Worker visa", ["scale-up worker", "scale up worker", "scale-up"]),
            ("Turkish Worker visa", ["turkish worker"]),
            ("High Potential Individual visa", ["high potential individual", "hpi visa", "hpi"]),
            ("Skilled Worker visa", ["skilled worker"]),
            ("Innovator Founder visa", ["innovator founder"]),
            ("Global Talent visa", ["global talent"]),
        ]
        for route_name, markers in route_names:
            if any(marker in normalized_question for marker in markers):
                return route_name
        return None

    def _dependant_identity_namespace(
        self,
        *,
        normalized: str,
        category: str | None,
        route_id: str | None,
    ) -> str:
        if route_id in {
            "uk-expansion-worker-visa",
            "religious-worker-visa",
            "international-sportsperson-visa",
            "scale-up-worker-visa",
            "turkish-worker-visa",
            "high-potential-individual-visa",
            "skilled-worker-visa",
            "innovator-founder-visa",
            "global-talent",
        }:
            return "work-visas"
        if "student visa" in normalized:
            return "student-visas"
        return category or "work-visas"

    def _risk_level(self, *, intent: str, missing_facts: list[str]) -> str:
        if missing_facts:
            return "needs_facts"
        if intent in {"fees", "eligibility", "documents"}:
            return "high"
        return "normal"

    def _detect_intent(self, question: str) -> str:
        normalized = question.lower()
        if self._is_dependant_identity_question(normalized):
            return "documents"
        if any(term in normalized for term in ["what visa can i apply for next", "what can i apply for next"]):
            return "general"
        if any(term in normalized for term in ["fee", "fees", "cost", "how much"]):
            return "fees"
        if any(term in normalized for term in ["settlement", "settle", "indefinite leave", "ilr"]):
            return "settlement"
        if any(term in normalized for term in ["document", "documents", "passport", "share code", "prove my right", "prove your right"]):
            return "documents"
        if any(term in normalized for term in ["eligible", "eligibility", "can i", "can a", "can my", "can someone", "do i need", "when can", "appeal", "refused", "refusal"]):
            return "eligibility"
        return detect_intent(question)

    def _avoid_topics(self, question: str) -> list[str]:
        normalized = question.lower()
        avoid = []
        if "right to rent" in normalized:
            avoid.append("right to work")
        if "standard visitor" in normalized and not any(
            marker in normalized for marker in ["not standard visitor", "not a standard visitor"]
        ):
            avoid.append("student visa")
        if "student visa" in normalized and any(
            marker in normalized for marker in ["not standard visitor", "not a standard visitor"]
        ):
            avoid.append("standard visitor")
        if "skilled worker" in normalized:
            avoid.append("seasonal worker")
        if "homes for ukraine" in normalized:
            avoid.extend(["creative worker", "certificate of sponsorship"])
        return avoid

    def _mentioned_entities(self, question: str) -> list[str]:
        normalized = question.lower()
        entities: list[str] = []
        markers = [
            ("Skilled Worker visa", ("skilled worker",)),
            ("Standard Visitor visa", ("standard visitor", "visit visa", "visitor visa")),
            ("Student visa", ("student visa",)),
            ("Graduate visa", ("graduate visa", "graduate route")),
            ("Global Talent visa", ("global talent",)),
            ("Family visa", ("family visa", "spouse", "partner", "parent", "child")),
            ("Immigration health surcharge", ("immigration health surcharge", "ihs", "health surcharge")),
            ("Administrative review", ("administrative review",)),
            ("Immigration appeal", ("appeal", "refusal", "refused")),
        ]
        for label, aliases in markers:
            if any(alias in normalized for alias in aliases):
                entities.append(label)
        return list(dict.fromkeys(entities))

    def _intent_summary(self, *, question: str, intent: str, mentioned_entities: list[str]) -> str:
        entities = ", ".join(mentioned_entities) if mentioned_entities else "unspecified UK immigration route"
        return f"{intent}: answer the user's question about {entities}: {question}"

    def _route_hint_overrides_category(
        self,
        *,
        question: str,
        category: str | None,
        route_hint_category: str | None,
        route_hint_namespace: str | None,
    ) -> bool:
        if not category or not route_hint_category or category == route_hint_category or not route_hint_namespace:
            return False
        normalized = question.lower()
        if route_hint_namespace == "skilled-worker-visa" and "skilled worker" in normalized:
            return any(
                marker in normalized
                for marker in [
                    "switch",
                    "switching",
                    "sponsor",
                    "certificate of sponsorship",
                    "job offer",
                ]
            )
        if route_hint_namespace == "eta" and any(
            marker in normalized for marker in ["eta", "electronic travel authorisation"]
        ):
            return True
        return False
