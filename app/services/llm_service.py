import json
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

async def gerar_parecer_rh(dados_preditivos: dict, nome_funcionario: str, api_key: str) -> dict:
    client = AsyncOpenAI(api_key=api_key)
    mb = dados_preditivos['metricas_base']
    
    prompt = f"""Atue como um Especialista em People Analytics sênior.
    O(A) funcionário(a) {nome_funcionario} possui as seguintes métricas preditivas calculadas pelo nosso sistema algorítmico:
    
    MÉTRICAS PREDITIVAS:
    - Risco de Turnover (Sair da empresa): {dados_preditivos['risco_turnover']}%
    - Risco de Burnout (Esgotamento): {dados_preditivos['risco_burnout']}%
    - Prontidão para Promoção: {dados_preditivos['chance_promocao']}%
    
    CONTEXTO HISTÓRICO:
    - Tempo no mesmo cargo: {mb['meses_no_cargo']} meses
    - Cursos opcionais concluídos: {mb['cursos_opcionais']}
    - Cursos obrigatórios atrasados: {mb['atrasos_cursos']}
    - Saldo de Férias Acumulado: {mb['saldo_ferias']} dias
    - Quantidade de atestados recentes: {mb['qtd_atestados']}
    - Score de Humor (Pulse): {mb['score_pulse']}/100
    
    ⚠️ REGRAS RESTRITAS DE INTERPRETAÇÃO (SIGA RIGOROSAMENTE):
    1. ESCALA DE RISCO (Turnover/Burnout):
       - 0% a 35%: Risco BAIXO/NATURAL. Não exija ações drásticas. O funcionário está estável.
       - 36% a 65%: Risco MODERADO. Sugira acompanhamento, 1:1, ou feedback.
       - Acima de 65%: Risco ALTO. Recomende intervenção imediata do gestor.
    
    2. REGRA DAS FÉRIAS: 
       - É NORMAL o funcionário ter até 30 dias de saldo acumulado. 
       - NUNCA sugira "Tirar Férias" a menos que o Risco de Burnout seja MAIOR que 50% OU o saldo seja MAIOR que 40 dias.
    
    3. ESCALA DE PROMOÇÃO:
       - Abaixo de 50%: Em desenvolvimento. Focar em feedback.
       - Acima de 70%: Alta prontidão. Avaliar novo ciclo ou aumento de responsabilidade.
    
    OBJETIVO:
    Analise esses dados e retorne APENAS um objeto JSON válido, contendo:
    {{
        "recomendacao_acao": "Ação direta. Ex: 'Manter Acompanhamento', 'Agendar 1:1', 'Avaliar Promoção', 'Alinhamento de Carreira'",
        "resumo_ia": "Um parágrafo analítico, maduro e sem alarmismo, justificando a ação com base na correlação dos dados apresentados."
    }}
    Não inclua marcações markdown como ```json. Apenas o objeto puro.
    """

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )
        texto = response.choices[0].message.content.strip()
        if texto.startswith("```json"):
            texto = texto[7:-3]
            
        return json.loads(texto)
    except Exception as e:
        logger.error(f"[LLM ERROR] Falha ao gerar parecer: {e}")
        return {
            "recomendacao_acao": "Análise Indisponível", 
            "resumo_ia": "O sistema não conseguiu gerar a recomendação baseada nas métricas."
        }