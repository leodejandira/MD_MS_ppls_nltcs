import httpx
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

async def get_tabela(tabela: str, usuario_id: str, tenant_id: int, supa_url: str, supa_key: str) -> list:
    endpoint = f"{supa_url}/rest/v1/{tabela}"
    headers = {"apikey": supa_key, "Authorization": f"Bearer {supa_key}"}
    params = {"usuario_id": f"eq.{usuario_id}", "tenant_id": f"eq.{tenant_id}"}
    
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(endpoint, headers=headers, params=params)
        return resp.json() if resp.status_code == 200 else []

async def upsert_predicao(usuario_id: str, tenant_id: int, resultados: dict, supa_url: str, supa_key: str):
    base_url = supa_url.rstrip('/')
    # Adicionamos o parâmetro on_conflict na URL para o Supabase saber o que fazer
    endpoint = f"{base_url}/rest/v1/predicoes_humanograma?on_conflict=usuario_id"
    
    headers = {
        "apikey": supa_key, 
        "Authorization": f"Bearer {supa_key}", 
        "Content-Type": "application/json",
        # Isso diz ao PostgREST para fazer o upsert
        "Prefer": "resolution=merge-duplicates"
    }
    
    payload = {
        "usuario_id": usuario_id,
        "tenant_id": tenant_id,
        "risco_turnover": resultados.get("risco_turnover", 0),
        "risco_burnout": resultados.get("risco_burnout", 0),
        "chance_promocao": resultados.get("chance_promocao", 0),
        "recomendacao_acao": resultados.get("recomendacao_acao", "N/A"),
        "resumo_ia": resultados.get("resumo_ia", "Análise não gerada."),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        # Se ainda der erro, o log vai nos dizer exatamente o porquê
        if resp.status_code not in [200, 201, 204]:
            logger.error(f"Erro no Upsert: {resp.status_code} - {resp.text}")
            resp.raise_for_status()