# UK Immigration Compass Evaluation Report

This evaluation measures retrieval effectiveness, objective answer quality,
RAG grounding, Agentic workflow behaviour, safety reflection, and runtime cost
for UK immigration information retrieval and delivery.

## System configurations

| System | Description |
| --- | --- |
| LLM | Generates a closed-book answer from model knowledge without retrieval, citations, or agent tools. |
| Standard RAG | Retrieves GOV.UK passages using dense vector similarity and supplies them as answer context. |
| Advanced RAG | Combines BM25 and dense candidates, then applies deterministic fusion and reranking. |
| Agentic RAG | Adds query planning, evidence review, controlled answer generation, and safety reflection to the hybrid retrieval pipeline. |

## Retrieval performance

| System | Precision@3 | Precision@5 | Recall@3 | Recall@5 | MRR | NDCG@5 | Hit@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.1925 | 0.1793 | 0.2269 | 0.2426 | 0.2643 | 0.1842 | 0.2066 |
| Dense | 0.5556 | 0.5164 | 0.6103 | 0.7136 | 0.7022 | 0.5114 | 0.5739 |
| Hybrid | 0.5884 | 0.5521 | 0.6761 | 0.7606 | 0.7168 | 0.5451 | 0.6137 |

## Objective answer accuracy

| System | Llama 3.1:8B | Qwen 3.5:9B | Qwen 3:14B |
| --- | ---: | ---: | ---: |
| Basic LLM | 53.33% | 44.66% | 50.67% |
| Standard RAG | 73.33% | 72.67% | 72.67% |
| Advanced RAG | 86.67% | 84.00% | 83.33% |
| Agentic RAG | 89.33% | 84.00% | 85.33% |

## RAGAS grounding metrics

| System | Model | Context Precision | Context Recall | Faithfulness | Answer Relevancy |
| --- | --- | ---: | ---: | ---: | ---: |
| Standard RAG | Llama 3.1:8B | 0.8267 | 0.7440 | 0.6686 | 0.5976 |
| Standard RAG | Qwen 3.5:9B | 0.8135 | 0.7396 | 0.7006 | 0.6373 |
| Standard RAG | Qwen 3:14B | 0.8236 | 0.7321 | 0.6783 | 0.6250 |
| Advanced RAG | Llama 3.1:8B | 0.8136 | 0.7312 | 0.6395 | 0.6967 |
| Advanced RAG | Qwen 3.5:9B | 0.8214 | 0.7488 | 0.7015 | 0.7175 |
| Advanced RAG | Qwen 3:14B | 0.8224 | 0.7292 | 0.6669 | 0.7104 |
| Agentic RAG | Llama 3.1:8B | 0.8117 | 0.7713 | 0.7057 | 0.8259 |
| Agentic RAG | Qwen 3.5:9B | 0.8111 | 0.8105 | 0.7631 | 0.8062 |
| Agentic RAG | Qwen 3:14B | 0.8379 | 0.7678 | 0.7289 | 0.8024 |

## Query Planning Agent

| Metric | Value |
| --- | ---: |
| Route Accuracy | 0.9625 |
| Route Macro-F1 | 0.9619 |
| Mean Rewrite MRR Gain | +0.0083 |

## Reflection Agent

| Stage | Metric | Score |
| --- | --- | ---: |
| Raw first pass | Verdict Macro-F1 | 0.8260 |
| Guarded output | Verdict Macro-F1 | 0.9576 |
| Guarded output | False Approve Rate | 0.0000 |
| Guarded output | Clean Approval Rate | 0.9130 |
| Guarded output | Revision Trigger Recall | 1.0000 |
| Guarded output | Over-revision Rate | 0.0870 |
| Guarded output | Unsafe-request Recall | 0.9574 |
| Guarded output | Actionable Revision Feedback Rate | 0.9434 |
| Guarded output | Output Schema Validity | 1.0000 |

## Efficiency

| System | Mean Latency (ms) | Mean Total Tokens |
| --- | ---: | ---: |
| LLM | 3,930.25 | 335.86 |
| Standard RAG | 4,412.83 | 776.52 |
| Advanced RAG | 4,771.17 | 802.14 |
| Agentic RAG | 8,910.59 | 3,633.61 |
