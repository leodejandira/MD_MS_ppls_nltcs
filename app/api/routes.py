from fastapi import APIRouter, HTTPException, BackgroundTasks
import logging
import httpx

from core.schemas import PredictRequest, PredictResponse
from services.db_service import get_tabela, upsert_predicao
from services.ml_service import calcular_metricas_preditivas
from services.llm_service import gerar_parecer_rh

router = APIRouter()
logger = logging.getLogger(__name__)

async def rotina_preditiva(req: PredictRequest):
    logger.info(f"Iniciando Motor Preditivo de RH para o Tenant: {req.tenant_id}...")
    
    try:
        # Garante que a URL base não termina com barra
        base_url = req.supabase_url.rstrip('/')
        
        headers = {
            "apikey": req.supabase_key, 
            "Authorization": f"Bearer {req.supabase_key}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient(timeout=20.0) as client:
            # 🎯 CORREÇÃO 1: A tabela chama 'usuarios', não 'funcionarios'
            endpoint_usuarios = f"{base_url}/rest/v1/usuarios?tenant_id=eq.{req.tenant_id}"
            resp = await client.get(endpoint_usuarios, headers=headers)
            resp.raise_for_status()
            lista_usuarios = resp.json()

        for user in lista_usuarios:
            user_id = user['id']
            nome = user.get('nome', 'Colaborador')
            logger.info(f"Analisando métricas de: {nome}")
            
            # 2. Ingestão de Dados
            promocoes = await get_tabela("historico_promocoes", user_id, req.tenant_id, base_url, req.supabase_key)
            
            # 🎯 CORREÇÃO 2: A tabela chama 'historico_cursos', não 'cursos_realizados'
            cursos = await get_tabela("historico_cursos", user_id, req.tenant_id, base_url, req.supabase_key)
            
            pulse_data = await get_tabela("pulse", user_id, req.tenant_id, base_url, req.supabase_key)
            atestados = await get_tabela("atestados", user_id, req.tenant_id, base_url, req.supabase_key)
            
            pulse = pulse_data[0] if pulse_data else {}
            ferias = user.get('saldo_ferias', 30)
            
            # 3. Engenharia de Features e Scoring Matemático
            metricas_ml = calcular_metricas_preditivas(
                usuario=user, 
                promocoes=promocoes, 
                cursos=cursos, 
                pulse=pulse,
                ferias_dias=ferias,
                qtd_atestados=len(atestados)
            )
            
            # 4. Interpretação Generativa da IA
            parecer_ia = await gerar_parecer_rh(metricas_ml, nome, req.openai_api_key)
            
            # 5. Consolidação e Escrita no Banco (predicoes_humanograma)
            resultado_final = {**metricas_ml, **parecer_ia}
            await upsert_predicao(user_id, req.tenant_id, resultado_final, base_url, req.supabase_key)

        logger.info("Pipeline Preditivo finalizado e gravado no Banco!")
        
    except Exception as e:
        logger.error(f"Erro fatal na rotina preditiva: {e}")

@router.post("/predizer", response_model=PredictResponse)
async def rodar_predicao(request: PredictRequest, background_tasks: BackgroundTasks):
    if not request.openai_api_key:
        raise HTTPException(status_code=400, detail="Chave da OpenAI ausente.")
        
    background_tasks.add_task(rotina_preditiva, request)
    
    return PredictResponse(
        status="sucesso", 
        mensagem="A análise de Machine Learning e Comportamento iniciou. O banco de dados será atualizado em breve."
    )