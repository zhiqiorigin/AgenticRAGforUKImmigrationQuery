# UKImmigrationCompass - 英国签证 AI 政策证据工作台

**项目描述：**  
面向英国签证与移民场景的 AI 辅助工作台，支持基于 GOV.UK 政策资料的 RAG / Agentic RAG 问答、案件事实管理、材料清单生成、引用溯源、回答可靠性审查与系统运行监控。

**技术栈：**  
React、TypeScript、Vite、React Router、Zustand、Tailwind CSS、Axios、SSE、FastAPI、Python、Pydantic、BFF、RAG、Agentic Workflow、GOV.UK 数据处理、pnpm workspace

**职责与成果：**

基于Agentic RAG的英国移民建议平台(React、Typescript、Nest.js、Python) Agentic RAG 



2025.12- 至今

项目描述：通过构建基于Agentic RAG的前后端平台，提供英国移民政策建议，辅助用户签证申请。





独立设计并落地项目全栈架构，覆盖前端工作台、NestJS BFF、Python Agentic RAG 服务及评估体系﻿﻿



封装 AI 流式对话能力，基于 SSE 支持 token 增量渲染、取消生成、错误处理、partial answer 保留与引用展示



设计 Chat 组件，支持 Markdown渲染、引用渲染及历史会话管理。



基于 NestJS 构建 BFF 中间层，统一聚合 AI / RAG / 政策数据 / 会话服务，提供页面级 API及基础监控



基于Python构建 Agentic RAG 服务，结合用户问题、案件事实、检索结果与工具调用生成结构化回答，并输出 citations、missing facts、unsupported claims 等结果。  

构建 Agentic RAG 服务及回答质量评估体系，结合用户问题、案件事实、检索结果与工具调用生成结构化回答，并对比 Baseline RAG / LLM Baseline 、评估汇总和错误分析，准确率较基础 LLM 提升42%。

**简历精简版：**

UKImmigrationCompass 是一个面向英国签证场景的 AI 政策证据工作台。我负责前端架构、核心交互和 BFF 层设计，基于 React 19 + TypeScript + Vite 构建多模块 SPA，并通过 FastAPI / Python 在前端与 AI / RAG / 政策数据服务之间封装 BFF，提供页面级 API、SSE 流式响应、政策引用、材料清单、可靠性审查和系统监控能力；同时设计 GOV.UK 政策资料处理、RAG / Agentic RAG 流程与评估体系，使系统能够完成可溯源的政策问答和证据化申请辅助。

**更短版本：**

负责英国签证 AI 政策证据工作台的前后端开发，使用 React 19 + TypeScript + Vite 构建多模块工作台，并使用 FastAPI + Python 设计 BFF 层，聚合 AI 问答、SSE 流式响应、GOV.UK 政策数据处理、RAG / Agentic RAG 检索增强和评估体系，支持政策引用溯源、材料清单、可靠性审查和系统运行监控。
