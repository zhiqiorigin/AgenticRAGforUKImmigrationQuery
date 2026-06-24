from app.core.agent_v2.contracts import AnswerContract, AnswerRequirement, EvidencePack, QueryPlan


def build_answer_contract(*, query_plan: QueryPlan, evidence_pack: EvidencePack) -> AnswerContract:
    requirements = []
    for index, point in enumerate(query_plan.answer_points[:4]):
        requirements.append(
            AnswerRequirement(
                id=point.id,
                requirement_text=point.text,
                priority="core" if index == 0 else "supporting",
                evidence_ids=list(evidence_pack.coverage_by_answer_point.get(point.id, [])),
            )
        )
    return AnswerContract(requirements=requirements)
