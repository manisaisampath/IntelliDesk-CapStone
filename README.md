# IntelliDesk – AI-Powered Intelligent Support Ticket Management System

<p align="center">
  <strong>An AI-powered platform for intelligent support ticket management, knowledge assistance, and automated workflows.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?logo=python" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi" />
  <img src="https://img.shields.io/badge/React-Frontend-61DAFB?logo=react" />
  <img src="https://img.shields.io/badge/TypeScript-Language-3178C6?logo=typescript" />
  <img src="https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker" />
  <img src="https://img.shields.io/badge/AI-RAG%20%7C%20MCP-purple" />
</p>

---

## Overview

IntelliDesk is an AI-powered support ticket management platform that simplifies customer support operations through intelligent automation and knowledge retrieval.

Traditional support systems often require manual ticket categorization, prioritization, troubleshooting, and response preparation. IntelliDesk addresses these challenges by combining Artificial Intelligence, Retrieval-Augmented Generation (RAG), semantic search, and Model Context Protocol (MCP) tools into a unified application.

The platform enables customers to create and track support tickets while administrators can manage tickets and use AI-powered tools to retrieve knowledge, find similar resolved tickets, and generate customer response drafts.

## Key Features

### 1. Intelligent Ticket Management
- Create and manage support tickets.
- Track ticket status and updates.
- Organize tickets for easier support management.
- Role-based access for customers and administrators.

### 2. AI-Powered Ticket Analysis
- Automated ticket classification.
- Priority prediction.
- Sentiment analysis.
- AI-assisted ticket summarization.

### 3. RAG-Based Knowledge Assistant
- Retrieves relevant information from indexed knowledge documents.
- Uses semantic search to find relevant troubleshooting content.
- Generates context-aware answers using retrieved information.
- Provides source citations to support generated answers.
- Supports fallback handling when reliable information is unavailable.

### 4. Semantic Similar Ticket Search
- Finds similar previously resolved support tickets.
- Uses embeddings and vector similarity.
- Helps administrators identify relevant solutions from historical tickets.

### 5. MCP-Based AI Agent
- Integrates Model Context Protocol (MCP) tools.
- Enables controlled tool-based ticket operations.
- Retrieves ticket information and similar resolved tickets.
- Supports AI-generated customer response drafts.
- Uses restricted tools and authorization checks.

### 6. AI Response Drafting
- Generates professional customer response drafts.
- Allows administrators to review and edit generated responses.
- Does not automatically send AI-generated replies.

### 7. Security and Access Control
- Authentication and role-based authorization.
- Restricted access to administrative AI functionality.
- Controlled MCP tool execution.
- Validation of AI-generated structured outputs.
- Protection against untrusted instructions in retrieved content.
- Human review before using generated response drafts.

### 8. Monitoring and Observability
- System health monitoring.
- API request and error tracking.
- AI request and latency monitoring.
- Token usage tracking when telemetry is available.
- Administrative monitoring dashboard.

---

## System Architecture

IntelliDesk follows a modular architecture that connects the frontend, backend, AI engine, and storage components.

**High-level workflow:**

1. Customers interact with the React frontend to create and track tickets.
2. The FastAPI backend handles authentication, ticket operations, and business logic.
3. The AI engine performs classification, sentiment analysis, retrieval, and response generation.
4. The RAG pipeline retrieves relevant knowledge using embeddings and vector search.
5. MCP tools allow the AI agent to interact with approved application functionality.
6. Database and vector storage maintain application and retrieval data.
7. Monitoring components track application and AI activity.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy, Alembic |
| AI/LLM | Groq API |
| Embeddings | Sentence Transformers – MiniLM |
| Vector Database | ChromaDB |
| AI Architecture | RAG, MCP, Semantic Search |
| Authentication | JWT |
| Containerization | Docker, Docker Compose |
| Backend Testing | Pytest |
| Frontend Testing | Vitest |
| End-to-End Testing | Playwright |
| Code Quality | Ruff, ESLint |
| CI/CD | GitHub Actions |

---

## Project Structure

```text
IntelliDesk/
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   └── alembic/
│
├── ai_engine/
│   ├── evaluation/
│   ├── embeddings/
│   ├── rag/
│   └── tests/
│
├── tests/
│
├── docs/
│
├── scripts/
│
├── docker-compose.yml
├── .env.example
├── AI_USAGE_LOG.md
└── README.md
```

*The structure above represents the main project components; individual files may vary across development versions.*

---

## Getting Started

Follow these steps to run IntelliDesk locally.

### Prerequisites

Install the following:

- Git
- Docker Desktop
- Docker Compose
- Groq API key

### 1. Clone the Repository

```bash
git clone https://github.com/manisaisampath/IntelliDesk-CapStone.git
```

### 2. Navigate to the Project

```bash
cd IntelliDesk-CapStone
```

### 3. Configure Environment Variables

Create a `.env` file using the example configuration:

```bash
cp .env.example .env
```

Add the required environment variables and configure your Groq API key.

**Never commit your `.env` file or expose API keys publicly.**

### 4. Start the Application

Ensure Docker Desktop is running, then execute:

```bash
docker compose up --build -d
```

### 5. Verify the Containers

```bash
docker compose ps
```

### 6. Access the Application

| Component | URL |
|---|---|
| Frontend | http://localhost:8080 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |

To stop the application:

```bash
docker compose down
```

---

## AI and RAG Workflow

The RAG pipeline enables IntelliDesk to answer support-related questions using relevant knowledge documents.

**Workflow:**

1. Knowledge documents are processed and divided into chunks.
2. MiniLM generates vector embeddings.
3. Embeddings are stored in ChromaDB.
4. A user query is converted into an embedding.
5. Relevant chunks are retrieved using vector similarity.
6. Hybrid reranking improves candidate ordering.
7. Retrieved context is passed to the LLM.
8. The generated response includes supporting citations where available.

The MCP agent complements this pipeline by using approved tools to retrieve ticket information and prepare response drafts.

---

## Testing and Quality Assurance

IntelliDesk uses multiple testing approaches to improve reliability.

- **Pytest:** Backend and AI engine unit and integration testing.
- **Vitest:** Frontend component and logic testing.
- **Playwright:** End-to-end application workflow testing.
- **Ruff:** Python linting and code quality.
- **ESLint:** Frontend code quality.
- **GitHub Actions:** Automated CI checks.

Evaluation scripts are also included for AI classification and RAG retrieval experiments.

Evaluation results should be interpreted alongside dataset size, ground-truth quality, and test limitations.

---

## Security Considerations

Security is an important part of IntelliDesk.

- Authentication and role-based access control.
- Restricted administrative operations.
- Controlled MCP tool permissions.
- Structured output validation.
- Untrusted-context handling in RAG prompts.
- Secret-safe logging practices.
- Human review of AI-generated response drafts.

AI-generated information should be reviewed before being used in customer support operations.

---

## Current Scope and Future Enhancements

### Current Implementation
- Customer and administrator workflows.
- Intelligent ticket analysis.
- RAG-based knowledge assistance.
- Semantic similar-ticket retrieval.
- MCP-based agent functionality.
- AI response drafting.
- Monitoring dashboard.
- Docker-based application deployment.
- Automated testing and CI checks.

### Future Enhancements
- Real-time customer support chat.
- Email notification integration.
- Customer feedback and response ratings.
- Expanded production evaluation datasets.
- Improved RAG retrieval and abstention evaluation.
- Advanced analytics and reporting.

---

## Learning Outcomes

This project provided practical experience in:

- Building full-stack applications.
- Developing REST APIs using FastAPI.
- Integrating LLMs into real-world applications.
- Implementing Retrieval-Augmented Generation.
- Working with vector databases and embeddings.
- Developing tool-using AI agents with MCP.
- Implementing authentication and authorization.
- Testing AI-powered applications.
- Containerizing applications using Docker.
- Monitoring application performance and AI usage.

---

## Author

**Balaga Mani Sai Sampath**

B.Tech – Computer Science and Engineering (AI & ML)

MVGR College of Engineering

**GitHub:** [manisaisampath](https://github.com/manisaisampath)

**Project Repository:** [IntelliDesk – Capstone Project](https://github.com/manisaisampath/IntelliDesk-CapStone)

---

<p align="center">
  <strong>IntelliDesk – Making Support Smarter with AI.</strong>
</p>
