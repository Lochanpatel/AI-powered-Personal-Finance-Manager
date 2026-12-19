from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter

from app.core.config import settings
from app.graphql.schema import graphql_router

app = FastAPI(title="FinanceAI API", version="0.1.0", description="Personal finance platform API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
app.include_router(graphql_router, prefix="/graphql")


@app.get("/health", tags=["infrastructure"])
def health() -> dict[str, str]:
    return {"status": "ok"}
