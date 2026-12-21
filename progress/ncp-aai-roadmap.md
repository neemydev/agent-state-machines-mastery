# NVIDIA Agentic AI Professional (NCP-AAI) — Study Roadmap

This is the detailed plan for **Part F** of `course-tracker.md`.
We start it only **after Parts A-E are done**.
We learn it **from scratch**: a new project, a new running example, nothing reused from Parts A-E.

Researched on 2026-12-21. NVIDIA tools change fast, so check each link again when we reach its section.

---

## 1. The exam in plain words

| Item | Value |
|---|---|
| Full name | NVIDIA-Certified Professional: Agentic AI (NCP-AAI) |
| Level | Professional (NVIDIA calls it "intermediate") |
| Questions | 60-70 |
| Time | 120 minutes, no breaks |
| Price | $200 |
| Pass mark | Not published. You only see pass or fail |
| Where | Online, from home. A proctor watches through your webcam. Booked on Certiverse |
| Language | English |
| Valid for | 2 years. To renew, you take the exam again |
| Retake | Wait 14 days, then pay again. At most 5 tries in 12 months |
| Booking | Up to 60 days ahead. Cancel at least 24 hours before, or you lose the money |
| Practice test | NVIDIA has none |
| Suggested experience | 1-2 years (web page) or 2-3 years (PDF guide). They disagree |

**What the questions look like** (one report only, so treat it as a hint):
short stories about a company building an AI tool, then 4-5 questions about it.
They ask "which should the developer do FIRST?" or "what is the MOST efficient choice?".
So learning facts is not enough. We must understand **why** one design is better than another.

**Official pages**
- Exam page: https://www.nvidia.com/en-us/learn/certification/agentic-ai-professional/
- Study guide (PDF): https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf
- Rules and FAQ: https://www.nvidia.com/en-us/learn/certification/#faq
- Badge: https://www.credly.com/org/nvidia/badge/nvidia-certified-professional-agentic-ai

---

## 2. The 10 exam domains and their 53 objectives

A **domain** is one topic area of the exam. Its weight is how much of the exam it is worth.
An **objective** is one thing the exam can test, numbered like `2.4`.
Every objective below is covered by at least one section (the last column).

> The PDF's contents page says Deployment is worth 5%. Its own page and the web page say 13%.
> With 13% the weights add up to 100%, so we use 13%.

### Domain 1 — Agent Architecture and Design (15%)
| # | Objective | Section |
|---|---|---|
| 1.1 | Design user interfaces for human-agent interaction | 47 |
| 1.2 | Implement reasoning and action frameworks (e.g. ReAct) | 18 |
| 1.3 | Configure agent-to-agent communication protocols | 21 |
| 1.4 | Manage short-term and long-term memory | 26 |
| 1.5 | Orchestrate multi-agent workflows | 20 |
| 1.6 | Apply logic trees, prompt chains, stateful orchestration | 19 |
| 1.7 | Integrate knowledge graphs for relational reasoning | 22 |
| 1.8 | Ensure adaptability and scalability of the architecture | 17, 23 |

### Domain 2 — Agent Development (15%)
| # | Objective | Section |
|---|---|---|
| 2.1 | Engineer prompts and dynamic prompt chains | 29 |
| 2.2 | Integrate multimodal models (text, vision, audio) | 32 |
| 2.3 | Build and connect custom tools, APIs, functions | 30 |
| 2.4 | Implement error handling (retry, graceful failure) | 31 |
| 2.5 | Conversation flows with real-time streaming and feedback | 33 |
| 2.6 | Evaluate and refine agent decision-making | 34 |

### Domain 3 — Evaluation and Tuning (13%)
| # | Objective | Section |
|---|---|---|
| 3.1 | Evaluation pipelines and task benchmarks | 41, 42 |
| 3.2 | Compare agent performance across tasks and datasets | 42, 43 |
| 3.3 | Collect and use structured user feedback | 44 |
| 3.4 | Tune model parameters (accuracy vs latency trade-offs) | 45 |
| 3.5 | Analyze results to guide optimization | 46 |

### Domain 4 — Deployment and Scaling (13%)
| # | Objective | Section |
|---|---|---|
| 4.1 | Deploy and orchestrate multi-agent systems at scale | 60, 62 |
| 4.2 | MLOps: CI/CD, monitoring, governance | 61 |
| 4.3 | Profile performance under distributed load | 62 |
| 4.4 | Scale with Docker, Kubernetes and load balancing | 59, 60 |
| 4.5 | Optimize cost while keeping high availability | 63 |

### Domain 5 — Cognition, Planning, and Memory (10%)
| # | Objective | Section |
|---|---|---|
| 5.1 | Memory for short- and long-term context | 26 |
| 5.2 | Reasoning frameworks (chain-of-thought, task decomposition) | 24 |
| 5.3 | Planning for multi-step decisions | 25 |
| 5.4 | Stateful orchestration for complex tasks | 27 |
| 5.5 | Adapt reasoning from past experience and feedback | 28 |

### Domain 6 — Knowledge Integration and Data Handling (10%)
| # | Objective | Section |
|---|---|---|
| 6.1 | Retrieval pipelines (RAG, embedded search, hybrid) | 35, 36 |
| 6.2 | Configure and optimize vector databases | 37 |
| 6.3 | ETL pipelines for enterprise data | 38 |
| 6.4 | Data quality checks, augmentation, preprocessing | 38 |
| 6.5 | Real-time reasoning over structured and unstructured data | 39, 40 |

### Domain 7 — NVIDIA Platform Implementation (7%)
| # | Objective | Section |
|---|---|---|
| 7.1 | NeMo Guardrails for safety and compliance | 51 |
| 7.2 | Deploy NIM microservices | 55 |
| 7.3 | Optimize workflows with the NeMo Agent Toolkit | 56 |
| 7.4 | TensorRT-LLM and Triton for lower latency | 57 |
| 7.5 | Multimodal input pipelines on NVIDIA hardware | 58 |

### Domain 8 — Run, Monitor, and Maintain (7%)
| # | Objective | Section |
|---|---|---|
| 8.1 | Monitoring dashboards and reliability metrics | 64, 65 |
| 8.2 | Track logs, errors, anomalies for root cause | 64 |
| 8.3 | Benchmark deployed agents against older versions | 66 |
| 8.4 | Automated tuning, retraining, versioning | 66 |
| 8.5 | Uptime, transparency and trust in production | 67 |

### Domain 9 — Safety, Ethics, and Compliance (5%)
| # | Objective | Section |
|---|---|---|
| 9.1 | System security and audit trails | 50 |
| 9.2 | Compliance guardrails (privacy, company policy) | 51, 52 |
| 9.3 | Reduce bias and toxicity | 52 |
| 9.4 | Layered safety (filters, escalation) | 51 |
| 9.5 | Licensing and regulation | 53 |

### Domain 10 — Human-AI Interaction and Oversight (5%)
| # | Objective | Section |
|---|---|---|
| 10.1 | UIs with user-in-the-loop | 47 |
| 10.2 | Structured feedback loops | 49 |
| 10.3 | Transparency (explain reasoning, trace decisions) | 49 |
| 10.4 | Human oversight and intervention | 48 |

---

## 3. How we study each section (the "thorough" rule)

Every section in Part F follows our usual steps, plus one more:

1. **Lesson** (`/lesson`): the idea explained from zero.
2. **Read**: the readings listed for that section, the main ones in full.
3. **Build**: a small piece of code in the new project, with tests, through intent → spec → plan.
   Some sections are reading only (for example GPU tools we cannot run on a Mac). Those say so.
4. **Exam check**: we write **5 practice questions** in the exam's style for that section's objectives,
   with the answer and **why the wrong answers are wrong**. They go in `exam-prep/questions/`.
5. **Log** (`/log-progress`).

A section is done only when all five steps are done.
By the end we have about 250 of our own practice questions, which matters because NVIDIA gives none.

**Order.** We do not go in exam order. We go in **learning order**: each section uses only what came before it.
For example, we learn RAG (section 36) before we evaluate RAG (section 42).

---

## 4. Setup we will need (section 16)

| What | Why | Cost |
|---|---|---|
| NVIDIA Developer Program account | Gives the free API key. May include one free DLI course (not confirmed) | Free |
| API key from build.nvidia.com | Lets us call NVIDIA's hosted models (Nemotron) with no GPU. Key starts with `nvapi-` | Free for learning. Users report about 40 requests per minute, so expect "429 too many requests" errors |
| `langchain-nvidia-ai-endpoints` | The LangChain package for NVIDIA models (`ChatNVIDIA`) | Free |
| Docker Desktop | Containers (section 59), and to run Triton in CPU mode | Free for personal use |
| kind or minikube | A small Kubernetes cluster on the laptop (section 60) | Free |
| A rented GPU for one day (optional) | To see TensorRT-LLM, NIM self-hosting and GPU metrics for real | A few dollars |

**What a Mac without an NVIDIA GPU cannot do:** run TensorRT-LLM, self-host NIM, run Dynamo, or read GPU metrics.
For these we read the docs and, if you want, rent a GPU for one day. The exam tests **when and why** to use them, not typing commands.

New key name for `.env.example` (empty): `NVIDIA_API_KEY`.

---

## 5. NVIDIA's official courses (optional, paid)

NVIDIA lists these five as the "certification learning path". All are self-paced, with a cloud lab.

| Course | Price | Time | What is inside | Domains it helps |
|---|---|---|---|---|
| **Building Agentic AI Applications With LLMs** | $90 | 8 h | Agent basics, structured output, tools and retrieval, knowledge graphs, multi-agent with LangGraph, data flywheels, human-in-the-loop, scaling | 1, 2, 3, 4, 5, 10 |
| **Building RAG Agents With LLMs** | $90 | 8 h | Model APIs, LangChain pipelines, dialog state, documents and chunking, embeddings and guardrails, FAISS, LLM-as-a-judge | 2, 4, 5, 6, 7, 9 |
| Evaluating RAG and Semantic Search Systems | $30 | 3 h | Measuring retrieval and generation separately, domain metrics, time-aware data | 3 |
| Adding New Knowledge to LLMs | $90 | 8 h | Data curation (NeMo Curator), evaluation, fine-tuning (SFT, DPO), quantization with TensorRT-LLM | 6 |
| Intro to Deploying RAG Pipelines for Production at Scale | $90 | 4 h | Docker Compose, Kubernetes, NIM Operator, GPU monitoring (DCGM, Prometheus, Grafana), autoscaling (HPA, Locust), multimodal RAG | 4, 8 |

**My advice:** if you buy only one, buy **Building Agentic AI Applications** (one exam-taker called it "basically the cheat code").
Second choice: **Building RAG Agents**. Take each course **after** we finish the matching module, as a check, not as the first lesson.
All five cost $390 in total, on top of the $200 exam.

**Free NVIDIA material**
- Agentic AI Explained (free, 1 h): in NVIDIA's course catalog.
- Securing Agents With NemoClaw and OpenShell (free, 4 h): https://www.nvidia.com/en-us/training/open-source/
- Agentic AI learning path page: https://developer.nvidia.com/topics/ai/agentic-ai-learning-path
- Build It Yourself With Agentic AI (videos): https://www.nvidia.com/en-us/on-demand/playlist/playList-0f3eeace-f3f7-45b7-9c94-fa6c0664f15a/
- Nemotron Labs (YouTube): https://www.youtube.com/playlist?list=PL5B692fm6--vEL0FwctKghCpyEnBGAQJA
- Example code: https://github.com/NVIDIA/GenerativeAIExamples
- Prompt engineering course (open source): https://github.com/NVDLI/llm-applications-with-prompt-engineering

---

## 6. Warning: the study guide is older than the tools

The study guide is dated **September 2025**. Since then some tools changed:

| Tool named in the guide | What happened | What we do |
|---|---|---|
| NeMo Agent Toolkit (also called Agent Intelligence Toolkit, AIQ Toolkit) — objective 7.3 | **End of life at the end of 2026.** Its parts moved to three new tools: **NeMo Relay** (watching and controlling agents), **NeMo Fabric** (running agents) and **NeMo Helix** (evaluating and hardening agents) | Learn what the toolkit did, because the exam may still ask. Do the hands-on work with Helix and Relay |
| Triton Inference Server | Renamed **Dynamo-Triton**. Same product, same docs | Learn both names |
| NeMo Microservices (Customizer, Evaluator) and the Data Flywheel blueprint | Reported as retired in 2026 (not fully confirmed) | Learn the *idea* of a data flywheel. Skip the old code |
| NeMo Framework | LLM training moved to Megatron-Bridge | Concept only. Not an agent tool |
| Llama Nemotron models | Now the **Nemotron 3** family | Use whatever build.nvidia.com offers |
| `python.langchain.com` and `docs.smith.langchain.com` links | Moved to `docs.langchain.com` | Use the new docs |

Before booking the exam (section 69), check the exam page for a newer study guide.

---

## 7. The sections, module by module

Each section lists its objectives, what we build, and what to read.
**[Guide]** marks a reading from NVIDIA's own study guide.

### Module F0 — Start

**16. Orientation and setup.** The exam, the 53 objectives as a checklist, the free NVIDIA API key, the first call to a Nemotron model, the new project, and the practice-question folder.
- Read: the exam page and the whole study guide PDF (above).
- Read: https://docs.api.nvidia.com/nim/docs/api-quickstart
- Read: https://docs.langchain.com/oss/python/integrations/chat/nvidia_ai_endpoints

### Module F1 — Agent architecture and design (Domain 1, 15%)

**17. What an agent is, from zero** (1.8). The classic agent types: simple reflex, model-based, goal-based, utility-based, learning. Reactive vs deliberative vs hybrid agents. Workflows vs agents.
- Russell and Norvig, *AIMA*, chapter 2 (agent types): https://aima.cs.berkeley.edu/
- Anthropic, Building effective agents: https://www.anthropic.com/engineering/building-effective-agents
- OpenAI, A practical guide to building agents (PDF): https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
- [Guide] Agentic AI: Towards Autonomous AI Agents: https://arxiv.org/abs/2502.05439

**18. ReAct: reason, then act** (1.2). Build a ReAct loop by hand, then with LangGraph. Compare it with plain function calling.
- ReAct paper: https://arxiv.org/abs/2210.03629
- Prompting guide, ReAct page: https://www.promptingguide.ai/techniques/react

**19. Workflow patterns and stateful orchestration** (1.6). Prompt chains, routing (logic trees), parallel steps, orchestrator-workers, evaluator-optimizer. Where the state lives.
- LangGraph, Workflows and agents: https://docs.langchain.com/oss/python/langgraph/workflows-agents
- Anthropic, Building effective agents (the five patterns): link in section 17

**20. Multi-agent systems** (1.5). Supervisor, network, hierarchical teams, handoffs. When more agents help, and when they only add cost.
- LangChain multi-agent docs: https://docs.langchain.com/oss/python/langchain/multi-agent
- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
- [Guide] What Are Multi-Agent Systems?: https://www.nvidia.com/en-us/glossary/multi-agent-systems/
- [Guide] Multi-agent fraud detection example: https://medium.com/@mariaprokofieva/catch-me-if-you-can-a-multi-agent-framework-for-financial-fraud-detection-03faa7caba7c

**21. How agents talk to each other: A2A and MCP** (1.3). MCP connects an agent to tools. A2A connects an agent to another agent. Build a tiny MCP server and an A2A "Agent Card".
- A2A protocol: https://a2a-protocol.org/latest/ (spec: https://a2a-protocol.org/latest/specification/)
- MCP intro: https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro
- MCP spec (version 2026-07-28): https://modelcontextprotocol.io/specification/2026-07-28

**22. Knowledge graphs** (1.7). Facts stored as links ("Ali → works at → Shop"). When a graph beats a vector search. GraphRAG.
- GraphRAG paper: https://arxiv.org/abs/2404.16130
- Microsoft GraphRAG docs: https://microsoft.github.io/graphrag/

**23. Designing for change and growth** (1.8). Modular agents, swappable models, config instead of hard-coded values, stateless workers that can be copied.
- [Guide] Agentic AI in the Factory (NVIDIA white paper): https://docs.nvidia.com/ai-enterprise/planning-resource/ai-factory-white-paper/latest/agentic-ai-in-the-factory.html
- [Guide] Three building blocks for AI virtual assistants (NIM Agent Blueprint): https://developer.nvidia.com/blog/three-building-blocks-for-creating-ai-virtual-assistants-for-customer-service-with-an-nvidia-nim-agent-blueprint/

### Module F2 — Cognition, planning and memory (Domain 5, 10%)

**24. Reasoning** (5.2). Chain-of-thought, self-consistency, tree of thoughts, breaking a task into parts.
- Chain-of-Thought: https://arxiv.org/abs/2201.11903
- Tree of Thoughts: https://arxiv.org/abs/2305.10601
- [Guide] Chain-of-thought prompting (Codecademy): https://www.codecademy.com/article/chain-of-thought-cot-prompting
- [Guide] LLMs are in-context learners: https://arxiv.org/abs/2310.10501

**25. Planning** (5.3). Plan-and-solve, plan-and-execute, re-planning when a step fails.
- Plan-and-Solve: https://arxiv.org/abs/2305.04091
- [Guide] Understanding the planning of LLM agents (survey): https://arxiv.org/abs/2402.02716

**26. Memory** (1.4, 5.1). Short-term memory (the conversation) vs long-term memory (saved facts). Memory types: episodic, semantic, procedural. Build both kinds.
- LangGraph memory concepts: https://docs.langchain.com/oss/python/concepts/memory
- Generative Agents (memory stream): https://arxiv.org/abs/2304.03442
- MemGPT: https://arxiv.org/abs/2310.08560 and Letta docs: https://docs.letta.com/
- CoALA (a map of agent memory and actions): https://arxiv.org/abs/2309.02427
- [Guide] AI agent memory (IBM): https://www.ibm.com/think/topics/ai-agent-memory

**27. Stateful orchestration** (5.4). Long tasks that pause and resume. Checkpoints. Keeping knowledge across steps.
- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence

**28. Learning from experience** (5.5). Reflexion and Self-Refine: the agent checks its own work and tries again.
- Reflexion: https://arxiv.org/abs/2303.11366
- Self-Refine: https://arxiv.org/abs/2303.17651

### Module F3 — Agent development (Domain 2, 15%)

**29. Prompt engineering** (2.1). System prompts, few-shot examples, dynamic prompts built from state, prompt chains. P-tuning as an idea.
- OpenAI prompt engineering: https://developers.openai.com/api/docs/guides/prompt-engineering
- Anthropic prompt engineering: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview
- Prompt Engineering Guide: https://www.promptingguide.ai/
- [Guide] Prompt engineering and P-tuning (NVIDIA): https://developer.nvidia.com/blog/an-introduction-to-large-language-models-prompt-engineering-and-p-tuning/

**30. Tools, APIs and structured output** (2.3). Good tool design, JSON schemas, structured output, calling real APIs.
- Function calling: https://developers.openai.com/api/docs/guides/function-calling
- Structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- Anthropic, Writing tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents

**31. Error handling** (2.4). Retry with backoff and jitter (waiting a bit longer each time, with some randomness), the circuit breaker (stop calling a broken service for a while), fallbacks, graceful failure.
- [Guide] Transient fault handling: https://learn.microsoft.com/en-us/azure/architecture/best-practices/transient-faults
- [Guide] Retry pattern: https://learn.microsoft.com/en-us/azure/architecture/patterns/retry
- [Guide] Circuit Breaker pattern: https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
- AWS, Timeouts, retries and backoff with jitter: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter

**32. Multimodal models** (2.2). Images in, audio in and out, a vision-language model on build.nvidia.com.
- Vision input: https://developers.openai.com/api/docs/guides/images-vision
- [Guide] Multimodal RAG with LlamaIndex, NIM and Milvus (video): https://www.youtube.com/watch?v=NaT5Eo97_I0
- Nemotron models: https://developer.nvidia.com/nemotron

**33. Streaming and conversation flow** (2.5). Stream tokens and status updates, let the user interrupt, collect a thumbs up or down.
- Streaming: https://developers.openai.com/api/docs/guides/streaming-responses
- LangGraph streaming: https://docs.langchain.com/oss/python/langgraph/streaming

**34. Judging the agent's decisions** (2.6). Did it pick the right tool? In the right order? A first look at measuring this. Module F5 goes deeper.
- [Guide] Design considerations of advanced agentic AI: https://medium.com/@official.indrajit.kar/design-considerations-of-advanced-agentic-ai-for-real-world-applications-c5ef317ba1e1

### Module F4 — Knowledge and data (Domain 6, 10%)

**35. Embeddings and semantic search, from zero** (6.1). Text as a list of numbers. Similar meaning gives similar numbers. Cosine similarity by hand.
- Getting started with embeddings: https://huggingface.co/blog/getting-started-with-embeddings
- Embedding models rundown: https://www.pinecone.io/learn/series/rag/embedding-models-rundown/

**36. RAG: retrieval-augmented generation** (6.1). Chunking, retrieval, reranking, hybrid search (keywords plus meaning).
- RAG paper: https://arxiv.org/abs/2005.11401
- RAG survey: https://arxiv.org/abs/2312.10997
- Chunking strategies: https://www.pinecone.io/learn/chunking-strategies/
- Rerankers: https://www.pinecone.io/learn/series/rag/rerankers/

**37. Vector databases** (6.2). FAISS and Milvus. Index types (flat, IVF, HNSW) and the trade-off between speed and accuracy.
- FAISS wiki: https://github.com/facebookresearch/faiss/wiki
- Milvus docs: https://milvus.io/docs
- Milvus hybrid search: https://milvus.io/docs/hybrid_search_with_milvus.md

**38. Getting data in: ETL and data quality** (6.3, 6.4). Extract text from PDFs and tables, clean it, remove personal data, check quality, add synthetic data.
- NeMo Retriever (document extraction): https://docs.nvidia.com/nemo/retriever/latest/
- NeMo Curator (data cleaning): https://docs.nvidia.com/nemo/curator/latest/home/welcome
- Data drift and quality (Evidently): https://www.evidentlyai.com/ml-in-production/data-drift

**39. Structured and unstructured data together** (6.5). The agent asks a database (SQL) and searches documents in one answer. Agentic RAG: the agent decides when to search.
- DeepLearning.AI, Building Agentic RAG with LlamaIndex: https://www.deeplearning.ai/courses/building-agentic-rag-with-llamaindex

**40. RAG or fine-tuning?** (6.5). When to add knowledge with retrieval, and when to train the model. Continued pretraining, SFT and DPO as ideas.
- [Guide] Make your LLM more accurate with RAG and fine-tuning: https://towardsdatascience.com/how-to-make-your-llm-more-accurate-with-rag-fine-tuning/
- NVIDIA course: Adding New Knowledge to LLMs (section 5 above)

### Module F5 — Evaluation and tuning (Domain 3, 13%)

**41. Evaluation basics** (3.1). Test sets, metrics, LLM-as-a-judge (a model grades another model's answer). Build an evaluation pipeline.
- LLM-as-a-judge (MT-Bench paper): https://arxiv.org/abs/2306.05685
- LangSmith evaluation concepts: https://docs.langchain.com/langsmith/evaluation-concepts
- OpenAI evals guide: https://developers.openai.com/api/docs/guides/evals
- DeepEval: https://deepeval.com/docs/getting-started

**42. Evaluating RAG** (3.1, 3.2). Measure retrieval and generation separately: faithfulness, answer relevance, context precision and recall.
- RAGAS docs: https://docs.ragas.io/en/stable/
- NVIDIA course: Evaluating RAG and Semantic Search Systems ($30, section 5 above)

**43. Evaluating agents and benchmarks** (3.2). Tool-call accuracy, goal success, trajectory checks (did it take sensible steps?). Public benchmarks.
- RAGAS agent metrics: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/agents/
- τ-bench: https://arxiv.org/abs/2406.12045 · AgentBench: https://arxiv.org/abs/2308.03688 · GAIA: https://arxiv.org/abs/2311.12983 · SWE-bench: https://arxiv.org/abs/2310.06770
- DeepLearning.AI, Evaluating AI Agents: https://www.deeplearning.ai/courses/evaluating-ai-agents

**44. User feedback and the data flywheel** (3.3). Collect ratings, turn them into test cases and training data, and improve in a loop.
- [Guide] Data flywheel (NVIDIA glossary): https://www.nvidia.com/en-us/glossary/data-flywheel/
- Data flywheel blueprint (read only, retired): https://github.com/NVIDIA-AI-Blueprints/data-flywheel

**45. Tuning: accuracy vs speed vs cost** (3.4). Temperature, top_p, max tokens, model size, quantization, prompt optimization with DSPy.
- DSPy: https://dspy.ai/
- NVIDIA, Inference optimization: https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/

**46. From results to fixes** (3.5). Read evaluation results, find the weakest step, fix only that, measure again. Hands-on with NeMo Helix.
- NeMo Helix: https://docs.nvidia.com/nemo-helix/documentation/home/ (start: https://docs.nvidia.com/nemo-helix/documentation/get-started)
- [Guide] AI Agents for Beginners, production lesson: https://microsoft.github.io/ai-agents-for-beginners/10-ai-agents-production/

### Module F6 — Humans and agents (Domain 10, 5%)

**47. User interfaces for agents** (1.1, 10.1). Chat UI, showing progress, showing sources, letting the user correct the agent. A small Gradio or Streamlit app.
- Google PAIR People + AI Guidebook: https://pair.withgoogle.com/guidebook/
- Microsoft HAX guidelines for human-AI interaction: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/

**48. Human-in-the-loop** (10.4). Approve before acting, escalate to a person, human-in-the-loop vs human-on-the-loop (approves every action vs watches and steps in).
- LangGraph interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
- [Guide] AI agents with human-in-the-loop: https://cobusgreyling.medium.com/ai-agents-with-human-in-the-loop-f910d0c0384b

**49. Transparency and feedback loops** (10.2, 10.3). Show why the agent decided something, trace every step, feed corrections back in.
- [Guide] Human-in-the-loop AI (HolisticAI): https://www.holisticai.com/blog/human-in-the-loop-ai
- Tracing docs: see section 64

### Module F7 — Safety, ethics and compliance (Domain 9, 5%)

**50. Threats and audit trails** (9.1). Prompt injection, excessive agency (the agent can do too much), data leaks. Log who did what, and when.
- OWASP Top 10 for LLM Applications 2026: https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/ (and 2025: https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/)
- OWASP Top 10 for Agentic Applications 2026: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
- Simon Willison, The lethal trifecta: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
- Design patterns against prompt injection: https://arxiv.org/abs/2506.08837

**51. Guardrails in layers, with NeMo Guardrails** (7.1, 9.2, 9.4). Input checks, output checks, topic limits, jailbreak detection, escalation to a person. Hands-on.
- NeMo Guardrails docs: https://docs.nvidia.com/nemo/guardrails/latest/index.html
- Install and tutorials: https://docs.nvidia.com/nemo/guardrails/get-started/installation-guide
- GitHub: https://github.com/NVIDIA-NeMo/Guardrails
- [Guide] Safer LLM apps with LangChain and NeMo Guardrails: https://developer.nvidia.com/blog/building-safer-llm-apps-with-langchain-templates-and-nvidia-nemo-guardrails/
- [Guide] Securing generative AI with NIM and NeMo Guardrails: https://developer.nvidia.com/blog/securing-generative-ai-deployments-with-nvidia-nim-and-nvidia-nemo-guardrails/
- garak (attack scanner): https://github.com/NVIDIA/garak

**52. Bias, toxicity and privacy** (9.2, 9.3). Measure toxic or biased output, mask personal data (PII).
- Hugging Face Evaluate (toxicity, bias): https://huggingface.co/docs/evaluate/index
- AI guardrails explainer (Coralogix): https://coralogix.com/ai-blog/ai-guardrails/ (the study guide's Aporia page no longer loads)

**53. Laws, standards and licences** (9.5). EU AI Act risk levels, NIST AI RMF, model and data licences.
- EU AI Act summary: https://artificialintelligenceact.eu/high-level-summary/
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework
- NIST Generative AI profile: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
- [Guide] IEEE Ethically Aligned Design: https://ethicsinaction.ieee.org/
- The study guide also links an FDA page on AI in medical devices. That link is now broken, so we skip it.

### Module F8 — The NVIDIA platform (Domain 7, 7%)

**54. Map of the NVIDIA stack** (reading). Where each tool sits: models (Nemotron), serving (NIM, Dynamo-Triton, Dynamo), speed engine (TensorRT-LLM), safety (Guardrails), data (Retriever, Curator), agent tools (Relay, Fabric, Helix), examples (Blueprints).
- NVIDIA AI Blueprints: https://build.nvidia.com/blueprints
- [Guide] AI agents blueprint: https://blogs.nvidia.com/blog/ai-agents-blueprint/

**55. NIM microservices** (7.2). A model packed in a container behind an OpenAI-style API. Hands-on with hosted NIM; self-hosting as reading.
- NIM for LLMs docs: https://docs.nvidia.com/nim/large-language-models/latest/introduction.html
- NIM page: https://developer.nvidia.com/nim
- [Guide] NIM inference on Run:ai: https://docs.run.ai/v2.20/Researcher/workloads/inference/nim-inference/

**56. NeMo Agent Toolkit and what replaced it** (7.3). What the toolkit did (one layer over LangChain and others, with profiling, evaluation and MCP). Then the same jobs with Relay and Fabric.
- Toolkit docs (archived): https://archive.docs.nvidia.com/nemo/agent-toolkit/1.9/index.html
- Migration guide: https://archive.docs.nvidia.com/nemo/agent-toolkit/1.9/resources/migration-guide.html
- NeMo Relay: https://docs.nvidia.com/nemo/relay/about-nemo-relay/overview
- NeMo Fabric: https://docs.nvidia.com/nemo/fabric/about-nemo-fabric/overview
- [Guide] Improve AI code generation with the Agent Intelligence Toolkit: https://developer.nvidia.com/blog/improve-ai-code-generation-using-nvidia-agent-intelligence-toolkit/

**57. Making inference fast: TensorRT-LLM and Dynamo-Triton** (7.4). Batching, KV cache, quantization, dynamic batching, model ensembles. Reading, plus Triton in CPU mode in Docker.
- [Guide] Mastering LLM techniques, inference optimization: https://developer.nvidia.com/blog/mastering-llm-techniques-inference-optimization/
- TensorRT-LLM docs: https://nvidia.github.io/TensorRT-LLM/
- Triton docs: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/index.html
- [Guide] Triton batchers: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html
- [Guide] Triton optimization: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/optimization.html
- [Guide] TensorRT best practices: https://docs.nvidia.com/deeplearning/tensorrt/latest/performance/best-practices.html
- NVIDIA Dynamo (newer, concept only): https://docs.nvidia.com/dynamo/latest

**58. Multimodal pipelines on NVIDIA** (7.5). PDF, image and audio input, all the way to an answer.
- NeMo Retriever: https://github.com/NVIDIA/NeMo-Retriever
- NVIDIA course: Deploying RAG Pipelines (multimodal part), section 5 above

### Module F9 — Deployment and scaling (Domain 4, 13%)

**59. Docker from zero** (4.4). What a container is, a Dockerfile, putting our agent API (FastAPI) in a container.
- Docker get-started path: https://docs.docker.com/learn/paths/get-started-with-docker-containers/

**60. Kubernetes from zero** (4.1, 4.4). Pods, deployments, services, load balancing, autoscaling (HPA). A small cluster on the laptop with kind.
- Kubernetes Basics: https://kubernetes.io/docs/tutorials/kubernetes-basics/
- Autoscaling: https://kubernetes.io/docs/concepts/workloads/autoscaling/
- [Guide] Kubernetes glossary (NVIDIA): https://www.nvidia.com/en-us/glossary/kubernetes/
- [Guide] Scaling LLMs with Triton and TensorRT-LLM on Kubernetes: https://developer.nvidia.com/blog/scaling-llms-with-nvidia-triton-and-nvidia-tensorrt-llm-using-kubernetes/

**61. MLOps and CI/CD** (4.2). Tests and evals run on every change, automatic release, approval gates (governance).
- GitHub Actions: https://docs.github.com/en/actions/get-started/understand-github-actions
- Google, MLOps levels 0, 1 and 2: https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning

**62. Load testing and profiling** (4.1, 4.3). Send fake traffic with Locust, find the slow step, read a GPU timeline (Nsight) as an idea.
- Nsight Systems: https://developer.nvidia.com/nsight-systems
- [Guide] DGX Cloud benchmarking: https://developer.nvidia.com/blog/measure-and-improve-ai-workload-performance-with-nvidia-dgx-cloud-benchmarking/
- [Guide] TensorRT-LLM performance analysis: https://nvidia.github.io/TensorRT-LLM/performance/perf-analysis.html

**63. Cost and high availability** (4.5). Model routing (a small model for easy questions), caching, replicas, scaling down at night.
- Hugging Face, Optimizing LLMs for speed and memory: https://huggingface.co/docs/transformers/llm_tutorial_optimization

### Module F10 — Run, monitor, maintain (Domain 8, 7%)

**64. Observability: logs, traces, metrics** (8.1, 8.2). Trace each agent step, find the root cause of an error. OpenTelemetry, Langfuse or Phoenix.
- OpenTelemetry GenAI conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/
- Langfuse: https://langfuse.com/docs/observability/overview
- Arize Phoenix: https://arize.com/docs/phoenix
- LangSmith observability: https://docs.langchain.com/langsmith/observability
- [Guide] Monitoring ML models in production (NVIDIA): https://developer.nvidia.com/blog/a-guide-to-monitoring-machine-learning-models-in-production

**65. Dashboards and GPU metrics** (8.1). Prometheus and Grafana. GPU metrics from DCGM (reading only on a Mac).
- Prometheus: https://prometheus.io/docs/introduction/overview/
- Grafana: https://grafana.com/docs/grafana/latest/fundamentals/getting-started/
- [Guide] Kube Prometheus for GPU telemetry: https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/kube-prometheus.html
- DCGM exporter metrics: https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html

**66. Comparing versions and retraining** (8.3, 8.4). Run the same test set on the new and old versions, version prompts and models, roll back safely.
- Evidently, model monitoring: https://www.evidentlyai.com/ml-in-production/model-monitoring

**67. Uptime and trust** (8.5). Reliability targets (SLOs: for example "99% of answers in under 3 seconds"), alerts, incident steps, being open with users about failures.
- [Guide] Monitoring data quality and integrity: https://towardsdatascience.com/monitoring-machine-learning-models-in-production-how-to-track-data-quality-and-integrity-391435c8a299/

### Module F11 — Capstone and exam

**68. Capstone.** One production-shaped multi-agent system that uses every module: RAG, tools, memory, guardrails, human approval, evaluation, containers, Kubernetes, tracing and dashboards.

**69. Exam preparation.** Check the exam page for a newer study guide. Re-take all our practice questions. Review the weakest domains. Do two timed mock exams (65 questions, 120 minutes). Then book.

---

## 8. Free full courses to use alongside (optional)

- Hugging Face Agents Course: https://huggingface.co/learn/agents-course/unit0/introduction
- Microsoft AI Agents for Beginners: https://github.com/microsoft/ai-agents-for-beginners
- DeepLearning.AI, AI Agents in LangGraph: https://www.deeplearning.ai/courses/ai-agents-in-langgraph
- DeepLearning.AI, Agentic AI (Andrew Ng): https://www.deeplearning.ai/courses/agentic-ai (check if it is free)
- LangChain Academy: https://academy.langchain.com/
- Berkeley Agentic AI course (lectures): https://rdi.berkeley.edu/agentic-ai/

## 9. Practice tests

NVIDIA has no official practice test.
Paid practice tests exist (Udemy, Whizlabs), but we could not check their quality.
**We will not use "exam dumps"** (copied real questions). They break NVIDIA's rules and can cost you the certificate.
Our own ~250 questions (one set per section) are the main practice.

## 10. Optional warm-up exam

**NCA-AMAD** (NVIDIA AI Model and Application Development, Associate) costs $125 and lasts 1 hour.
Agentic AI is its biggest domain (17%). It is a cheaper way to try NVIDIA's exam style first. Not required.
https://www.nvidia.com/en-us/learn/certification/ai-model-application-development-associate/

## 11. Budget

| Item | Cost |
|---|---|
| Exam | $200 |
| NVIDIA courses, the two recommended | $180 |
| NVIDIA courses, all five | $390 |
| Rented GPU for one day (optional) | a few dollars |
| Everything else | free |
