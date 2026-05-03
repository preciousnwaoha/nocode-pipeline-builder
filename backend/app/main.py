from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.files import router as files_router
from app.api.routes.health import router as health_router
from app.api.routes.knowledge_bases import router as knowledge_bases_router
from app.api.routes.runs import router as runs_router
from app.api.routes.workflows import router as workflows_router
from app.db.engine import init_db
from app.domain.nodes.executors.api import ApiExecutor
from app.domain.nodes.executors.codeexecution import CodeExecutionExecutor
from app.domain.nodes.executors.fileloader import FileLoaderExecutor
from app.domain.nodes.executors.input import InputExecutor
from app.domain.nodes.executors.llm import LLMExecutor
from app.domain.nodes.executors.output import OutputExecutor
from app.domain.nodes.executors.text import TextExecutor
from app.domain.nodes.executors.time import TimeExecutor
from app.domain.nodes.executors.urlscraper import UrlScraperExecutor
from app.domain.nodes.executors.wait import WaitExecutor
from app.domain.nodes.executors.websearch import WebSearchExecutor
from app.domain.nodes.executors.text_splitter import TextSplitterExecutor
from app.domain.nodes.executors.vector_upsert import VectorUpsertExecutor
from app.domain.nodes.executors.vector_retrieve import VectorRetrieveExecutor
from app.domain.nodes.executors.workflownode import WorkflowNodeExecutor
from app.domain.nodes.registry import default_registry

# ---------------------------------------------------------------------------
# Register node executors.
# Nodes without an executor fail clearly at run time with a message naming
# the missing type. Add executors here as they are implemented.
# ---------------------------------------------------------------------------
default_registry.register("input",         InputExecutor())
default_registry.register("text",          TextExecutor())
default_registry.register("output",        OutputExecutor())
default_registry.register("time",          TimeExecutor())
default_registry.register("wait",          WaitExecutor())
default_registry.register("llm",           LLMExecutor())
default_registry.register("webSearch",     WebSearchExecutor())
default_registry.register("api",           ApiExecutor())
default_registry.register("fileLoader",    FileLoaderExecutor())
default_registry.register("urlScraper",    UrlScraperExecutor())
default_registry.register("codeExecution",  CodeExecutionExecutor())
default_registry.register("workflow",       WorkflowNodeExecutor())
default_registry.register("textSplitter",   TextSplitterExecutor())
default_registry.register("vectorUpsert",   VectorUpsertExecutor())
default_registry.register("vectorRetrieve", VectorRetrieveExecutor())
# Not yet implemented: youtubeTranscript


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="No-Code AI Pipeline Builder", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"Ping": "Pong"}


app.include_router(health_router)
app.include_router(files_router)
app.include_router(workflows_router)
app.include_router(runs_router)
app.include_router(knowledge_bases_router)
