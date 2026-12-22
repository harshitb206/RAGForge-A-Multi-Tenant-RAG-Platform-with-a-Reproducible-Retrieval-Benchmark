# Research Notes: Context Compression & Answer Verification in RAG Systems

## 1. Context Compression in Information Retrieval

### Motivation
In Retrieval-Augmented Generation (RAG), feeding full candidate chunks (500–1000 tokens each) into the LLM context window often introduces noise, dilutes query focus, and inflates generation latency and token cost.

### Method: Sentence Relevance Extraction
Local deterministic sentence extraction segments retrieved chunks into sentences, scores each sentence using query term TF-IDF overlap, and retains only high-scoring sentences.

$$\text{Score}(S, Q) = \sum_{t \in Q \cap S} \text{TF}(t, S) \times \text{IDF}(t)$$

### Citation Metadata Invariance
A critical constraint in research-grade RAG systems is citation integrity. When chunk text is compressed into relevant sentences, all parent chunk metadata—including `document_id`, `chunk_id`, `page_number`, `chunk_index`, first-stage retrieval score, and second-stage rerank score—must be strictly preserved.

---

## 2. Answer Verification & Claim Grounding

### Motivation
LLMs frequently hallucinate facts or extrapolate beyond provided workspace context. Answer verification splits generated answers into individual atomic claims and verifies claim validity against context prior to presentation.

### Verification Scoring Model
- **Exact Match**: Direct substring match yields confidence score 1.0.
- **Token & Entity Overlap**: Computes Jaccard/Dice overlap between claim tokens/entities and context tokens.
- **Single Retry Protocol**: If an answer falls below the verification threshold $\tau$ (default 0.70), the system executes a single prompt refinement:

```
IMPORTANT GROUNDING INSTRUCTION: Your previous answer contained ungrounded or unsupported claims. Answer STRICTLY using ONLY facts explicitly supported by the provided CONTEXT. If the context does not support a claim, omit it entirely.
```
