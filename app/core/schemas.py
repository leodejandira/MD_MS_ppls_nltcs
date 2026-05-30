from pydantic import BaseModel

class PredictRequest(BaseModel):
    tenant_id: int
    openai_api_key: str
    supabase_url: str
    supabase_key: str

class PredictResponse(BaseModel):
    status: str
    mensagem: str