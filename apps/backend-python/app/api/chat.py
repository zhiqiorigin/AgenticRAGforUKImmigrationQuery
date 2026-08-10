import asyncio
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.memory.conversation_memory import InvalidConversationIdError, ConversationNotFoundError
from app.core.agent_core.service import get_agent_core_service
from app.core.agent_core.runtime.events import (
    AgentRunEventEmitter,
    bind_agent_event_emitter,
    get_public_event_store,
)
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service
from app.database import SessionLocal, get_db
from app.core.agent_core.runtime.run_registry import get_active_run_registry
from app.schemas.agent_events import (
    PublicActivityEvent,
    PublicActivityKind,
    PublicActivityStatus,
    PublicAnswerDeltaEvent,
    PublicErrorEvent,
    PublicFinalEvent,
    PublicThinkingEvent,
    PublicRunErrorCode,
    PublicRunErrorStatus,
    public_agent_event_payload,
)
from app.schemas.chat import (
    AgenticQueryRequest,
    ChatRequest,
    ChatResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from app.observability import runtime_metrics

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])
PUBLIC_THINKING_DELTA_INTERVAL_SECONDS = 0.035
PUBLIC_ANSWER_DELTA_INTERVAL_SECONDS = 0.02
PUBLIC_TOOL_STARTED_DISPLAY_SECONDS = 0.12


@router.post("/simple", response_model=ChatResponse)
async def simple_chat(request: ChatRequest):
    try:
        llm_service = get_llm_service()
        answer = await llm_service.generate(
            prompt=request.message,
            system_prompt=request.system_prompt,
        )
        return ChatResponse(answer=answer, model=llm_service.model_name)
    except Exception as exc:
        logger.exception("Simple chat failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/rag", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    try:
        rag_service = get_rag_service()
        return await rag_service.query(
            db=db,
            question=request.question,
            top_k=request.top_k,
            knowledge_base_id=request.knowledge_base_id,
            category=request.category,
            known_facts=request.known_facts,
            prior_intent=request.prior_intent,
            system_prompt=request.system_prompt,
            run_id=request.run_id,
        )
    except Exception as exc:
        logger.exception("RAG query failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/agentic", response_model=RAGQueryResponse)
async def agentic_query(request: AgenticQueryRequest, db: Session = Depends(get_db)):
    try:
        agent_service = get_agent_core_service()
        response = await agent_service.query(
            db=db,
            question=request.question,
            knowledge_base_id=request.knowledge_base_id,
            conversation_id=request.conversation_id,
            user_id=request.user_id,
            case_id=request.case_id,
            run_id=request.run_id,
            application_context=request.application_context,
            image_attachments=request.image_attachments,
        )
        db.commit()
        return response
    except InvalidConversationIdError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid conversation_id") from exc
    except ConversationNotFoundError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    except asyncio.TimeoutError as exc:
        db.rollback()
        raise HTTPException(status_code=504, detail="Agent run timed out") from exc
    except Exception as exc:
        db.rollback()
        logger.exception("Agentic query failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/agentic/stream")
async def agentic_query_stream(
    request: AgenticQueryRequest,
):
    return StreamingResponse(
        _stream_agentic_query(request=request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )


async def _stream_agentic_query(request: AgenticQueryRequest):
    agent_service = get_agent_core_service()
    store = get_public_event_store()
    emitter_factory = lambda: AgentRunEventEmitter(run_id=request.run_id, store=store)
    probe = emitter_factory()
    # A reconnect carries the last event the browser actually applied.  Replay
    # only subsequent events, rather than replaying the whole run and relying
    # on the browser to discard it all.
    replay_events = probe.replay(after_sequence=request.after_sequence)
    all_stored_events = probe.replay()
    replay_is_terminal = bool(
        all_stored_events
        and isinstance(all_stored_events[-1], (PublicFinalEvent, PublicErrorEvent))
    )

    if replay_is_terminal:
        for event in replay_events:
            payload = json.dumps(
                public_agent_event_payload(event),
                ensure_ascii=False,
                separators=(",", ":"),
            )
            yield f"id: {event.sequence}\ndata: {payload}\n\n"
        return

    async def run_agent(emitter: AgentRunEventEmitter) -> None:
        worker_db = SessionLocal()
        if not all_stored_events:
            emitter.emit_run_started()
        else:
            emitter.emit_status(
                phase="planning",
                label="Resuming the interrupted request",
            )
        with bind_agent_event_emitter(emitter):
            try:
                response = await agent_service.query(
                    db=worker_db,
                    question=request.question,
                    knowledge_base_id=request.knowledge_base_id,
                    conversation_id=request.conversation_id,
                    user_id=request.user_id,
                    case_id=request.case_id,
                    run_id=emitter.run_id,
                    application_context=request.application_context,
                    image_attachments=request.image_attachments,
                )
                worker_db.commit()
            except asyncio.CancelledError:
                runtime_metrics.record_agent("cancelled")
                worker_db.rollback()
                emitter.emit_error(
                    status=PublicRunErrorStatus.CANCELLED,
                    code=PublicRunErrorCode.CANCELLED,
                    message="The request was cancelled.",
                    retryable=True,
                )
                raise
            except InvalidConversationIdError:
                runtime_metrics.record_agent("failed")
                worker_db.rollback()
                emitter.emit_error(
                    status=PublicRunErrorStatus.FAILED,
                    code=PublicRunErrorCode.INTERNAL_ERROR,
                    message="The conversation identifier is invalid.",
                    retryable=False,
                )
            except ConversationNotFoundError:
                runtime_metrics.record_agent("failed")
                worker_db.rollback()
                emitter.emit_error(
                    status=PublicRunErrorStatus.FAILED,
                    code=PublicRunErrorCode.INTERNAL_ERROR,
                    message="The conversation could not be found.",
                    retryable=False,
                )
            except asyncio.TimeoutError:
                runtime_metrics.record_agent("timeout")
                worker_db.rollback()
                emitter.emit_error(
                    status=PublicRunErrorStatus.TIMED_OUT,
                    code=PublicRunErrorCode.TIMEOUT,
                    message="The assistant took too long to complete this request.",
                    retryable=True,
                )
            except Exception:
                runtime_metrics.record_agent("failed")
                worker_db.rollback()
                logger.exception("Agentic stream failed")
                emitter.emit_error(
                    status=PublicRunErrorStatus.FAILED,
                    code=PublicRunErrorCode.INTERNAL_ERROR,
                    message="The assistant could not complete this request.",
                    retryable=True,
                )
            else:
                runtime_metrics.record_agent("completed")
                emitter.emit_verified_answer_stream(response)
            finally:
                worker_db.close()

    emitter, is_run_owner = await get_active_run_registry().get_or_start(
        run_id=request.run_id,
        create=run_agent,
        emitter_factory=emitter_factory,
    )
    cursor = request.after_sequence
    try:
        for event in replay_events:
            payload = json.dumps(
                public_agent_event_payload(event),
                ensure_ascii=False,
                separators=(",", ":"),
            )
            yield f"id: {event.sequence}\ndata: {payload}\n\n"
            cursor = event.sequence
        while True:
            if is_run_owner:
                event = await emitter.next_event()
                events = [event]
            else:
                events = emitter.replay(after_sequence=cursor)
                if not events:
                    await asyncio.sleep(0.1)
                    continue
            for event in events:
                if event.sequence <= cursor:
                    continue
                payload = json.dumps(
                    public_agent_event_payload(event), ensure_ascii=False, separators=(",", ":")
                )
                yield f"id: {event.sequence}\ndata: {payload}\n\n"
                cursor = event.sequence
                if isinstance(event, (PublicFinalEvent, PublicErrorEvent)):
                    return
                if isinstance(event, PublicThinkingEvent) and event.type == "thinking.delta":
                    await asyncio.sleep(PUBLIC_THINKING_DELTA_INTERVAL_SECONDS)
                if isinstance(event, PublicAnswerDeltaEvent):
                    await asyncio.sleep(PUBLIC_ANSWER_DELTA_INTERVAL_SECONDS)
                if isinstance(event, PublicActivityEvent) and event.kind == PublicActivityKind.TOOL and event.status == PublicActivityStatus.STARTED:
                    await asyncio.sleep(PUBLIC_TOOL_STARTED_DISPLAY_SECONDS)
    finally:
        # The run registry owns the worker lifetime. Closing this subscriber
        # must not cancel an Agent that a reconnect can resume.
        pass


@router.post("/query", response_model=RAGQueryResponse)
async def legacy_rag_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    return await rag_query(request, db)
