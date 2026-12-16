from datetime import datetime
import json
from typing import Dict, List, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

import db
from util import summarize_context

router = APIRouter()


class ScoredInferenceItem(BaseModel):
    """Item extraído ou classificado com sua pontuação de confiança/relevância."""

    value: str = Field(..., description="Valor extraído ou classificação sugerida.")
    points: float = Field(
        ..., description="Pontuação combinada (confiança e posição temporal na chamada)."
    )


class InferenceResultsResponse(BaseModel):
    """Schema de resposta consolidada para `/get_all_inference_results/`."""

    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "rua_ou_logradouro": [{"value": "BR-100", "points": 34.0105}],
                "numero": [{"value": "677", "points": 33.3295}],
                "bairro": [{"value": "Jardim Maravilha", "points": 44.9395}],
                "municipio": [{"value": "Brasília", "points": 44.9395}],
                "complemento": [{"value": "Apartamento 27", "points": 29.937}],
                "ponto_de_referencia": [{"value": "Igreja São Miguel", "points": 30.4605}],
                "nome_do_solicitante": [{"value": "Pedro Paulo", "points": 34.2685}],
                "setor_ou_via_df": [{"value": "Asa Norte", "points": 41.2}],
                "quadra_df": [{"value": "706", "points": 39.8}],
                "bloco_ou_conjunto_df": [{"value": "Bloco B", "points": 35.1}],
                "lote_df": [],
                "regiao_administrativa_df": [{"value": "Plano Piloto", "points": 42.0}],
                "Fato Ocorrendo Neste Momento ?": [{"value": "Sim", "points": 78.5}],
                "Autor Do Fato No Local ?": [{"value": "Não", "points": 65.0}],
                "Autor Do Fato Armado ?": [{"value": "Não", "points": 72.1}],
                "Feridos Com Risco de Morte ?": [{"value": "Sim", "points": 81.4}],
                "Risco De Tumulto ?": [{"value": "Não", "points": 70.0}],
                "Lei Maria da Penha ?": [{"value": "Não", "points": 85.2}],
                "descricao_breve": [
                    {
                        "value": "Motoqueiro sofreu queda na BR-100, está consciente e respira, com dor intensa.",
                        "points": 12.5,
                    }
                ],
                "outras_observacoes": [
                    {
                        "value": "Capacete foi removido na queda.",
                        "points": 12.5,
                    }
                ],
                "natureza_inicial": [
                    {"value": "Acidente de Trânsito Com Vítima", "points": 37.5},
                    {"value": "Queda de Motocicleta", "points": 25.23},
                ],
                "envolvimentos": {
                    "Pedro Paulo": {"Solicitante": 0.92},
                    "Vicente": {"Vítima": 0.88},
                },
                "transcricao": "Atendente: Corpo de Bombeiros, em que posso ajudar?\nSolicitante: Um motoqueiro caiu aqui na BR-100...",
            }
        },
    )

    # Entidades de endereço e solicitante (NER)
    rua_ou_logradouro: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Nome da rua, logradouro, avenida ou rodovia."
    )
    numero: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Número principal do endereço."
    )
    bairro: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Nome do bairro."
    )
    municipio: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Nome do município ou cidade."
    )
    complemento: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Complemento do endereço (ex.: apt 301, casa A)."
    )
    ponto_de_referencia: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Ponto de referência próximo ao local."
    )
    nome_do_solicitante: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        description="Nome do solicitante (ou pessoas identificadas na chamada como fallback).",
    )
    pessoa: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Nomes de pessoas mencionados na chamada."
    )

    # Entidades específicas de endereçamento do Distrito Federal (quando INCLUDE_DF_SCHEMA=True)
    setor_ou_via_df: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Setor, Superquadra ou Via principal no DF."
    )
    quadra_df: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Número ou identificador da Quadra no DF."
    )
    bloco_ou_conjunto_df: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Letra ou número do Bloco ou Conjunto no DF."
    )
    lote_df: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Número do Lote no DF."
    )
    regiao_administrativa_df: Optional[List[ScoredInferenceItem]] = Field(
        default=None, description="Região Administrativa no DF."
    )

    # Classificações booleanas de risco/contexto (NER)
    fato_ocorrendo_neste_momento: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Fato Ocorrendo Neste Momento ?",
        description="Indica se o fato relatado está ocorrendo no momento ('Sim' / 'Não').",
    )
    autor_do_fato_no_local: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Autor Do Fato No Local ?",
        description="Indica se o autor do fato está no local ('Sim' / 'Não').",
    )
    autor_do_fato_armado: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Autor Do Fato Armado ?",
        description="Indica se o autor do fato estava armado ('Sim' / 'Não').",
    )
    feridos_com_risco_de_morte: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Feridos Com Risco de Morte ?",
        description="Indica se há feridos com risco de morte ('Sim' / 'Não').",
    )
    risco_de_tumulto: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Risco De Tumulto ?",
        description="Indica se há risco de tumulto ('Sim' / 'Não').",
    )
    lei_maria_da_penha: Optional[List[ScoredInferenceItem]] = Field(
        default=None,
        alias="Lei Maria da Penha ?",
        description="Indica se a ocorrência se enquadra na Lei Maria da Penha ('Sim' / 'Não').",
    )

    # Interpretação, classificação da ocorrência e transcrição
    descricao_breve: List[ScoredInferenceItem] = Field(
        default_factory=list,
        description="Resumo factual telegráfico dos fatos relatados pelo solicitante.",
    )
    outras_observacoes: List[ScoredInferenceItem] = Field(
        default_factory=list,
        description="Dados factuais extras que não couberam na descrição breve.",
    )
    natureza_inicial: List[ScoredInferenceItem] = Field(
        default_factory=list,
        description="Lista ranqueada de naturezas prováveis/decisivas da ocorrência.",
    )
    envolvimentos: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Mapa de pessoa para papel na ocorrência e pontuação ponderada (ex.: {'João': {'Vítima': 0.85}}).",
    )
    transcricao: str = Field(
        default="",
        description="Transcrição completa da chamada concatenada em linhas.",
    )


def _to_float_timestamp(val) -> float:
    if isinstance(val, datetime):
        return val.timestamp()
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            return float(val)
        except ValueError:
            try:
                return datetime.fromisoformat(val).timestamp()
            except ValueError:
                return 0.0
    return 0.0


@router.get("/get_transcriptions/", response_class=JSONResponse)
def get_transcriptions(id_emergencia: int) -> dict:
    """
    Get the full transcription for a specific emergency.
    """
    with db.get_db_connection() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT et.part, et.horario_de_transcricao, et.actor, et.start_time
                FROM emergency_transcripts et
                WHERE et.id_emergencia = %s
                ORDER BY et.start_time ASC
                """,
                (id_emergencia,),
            )
            transcript_parts = cursor.fetchall()

    full_transcription = []
    if transcript_parts:
        for cols in transcript_parts:
            text = cols[0]
            actor = cols[2]
            transcription_time = cols[1]
            audio_time = cols[3]
            full_transcription.append(
                {
                    "actor": actor,
                    "text": text,
                    "transcription_time": transcription_time,
                    "audio_time": audio_time,
                }
            )

    return {"transcripts": full_transcription}


@router.get(
    "/get_all_inference_results/",
    response_class=JSONResponse,
    response_model=InferenceResultsResponse,
)
def get_all_inference_results(id_emergencia: int) -> InferenceResultsResponse:
    """
    Get all consolidated inference results (NER entities, risk classifications,
    brief description, nature rankings, involvements, and full transcript) for a
    specific emergency session.
    """
    with db.get_db_connection() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM resultados_inferencia WHERE id_emergencia = %s",
                (id_emergencia,),
            )
            inference_rows = cursor.fetchall()
            inference_columns = [
                desc[0] for desc in (cursor.description or [])
            ]

            cursor.execute(
                """
                SELECT et.part, et.horario_de_transcricao, et.actor
                FROM emergency_transcripts et
                WHERE et.id_emergencia = %s
                ORDER BY et.start_time ASC
                """,
                (id_emergencia,),
            )
            transcript_parts = cursor.fetchall()

    inference_results = [
        {inference_columns[n]: row[n] for n in range(len(inference_columns))}
        for row in (inference_rows or [])
    ]
    transcript_parts = transcript_parts or []

    if len(transcript_parts) > 0:
        full_transcription = "\n".join(
            [
                part[0] if not isinstance(part[2], str) else f"{part[2]}: {part[0]}"
                for part in transcript_parts
            ]
        )
    else:
        full_transcription = ""

    inference_sorted = summarize_context(inference_results)
    inference_sorted["transcricao"] = full_transcription

    nat_decisivas = inference_sorted["classificacao_decisiva"]
    nat_prob = inference_sorted["classificacoes_provaveis"]

    if len(nat_decisivas) > 0:
        smallest_dec_point = min([nat["points"] for nat in nat_decisivas])
    else:
        smallest_dec_point = 100.0

    for nat in nat_prob:
        nat["points"] = (nat["points"] / 100) * smallest_dec_point
    inference_sorted["natureza_inicial"] = nat_decisivas + nat_prob
    inference_sorted["natureza_inicial"] = sorted(
        inference_sorted["natureza_inicial"],
        key=lambda nat: nat["points"],
        reverse=True,
    )
    del inference_sorted["classificacao_decisiva"]
    del inference_sorted["classificacoes_provaveis"]

    return inference_sorted


@router.get("/get_cluster_metrics/", response_class=JSONResponse)
def get_cluster_metrics() -> dict:
    with db.get_db_connection() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute("SELECT * FROM metrics")
            columns = [description[0] for description in (cursor.description or [])]
            metrics = cursor.fetchall()

    result = [{c: m[i] for i, c in enumerate(columns)} for m in (metrics or [])]
    for r in result:
        r["readings_time"] = _to_float_timestamp(r.get("readings_time"))
        r["metrics_dict"] = {
            k: float(v) for k, v in json.loads(r["metrics_dict"]).items()
        }

    most_recents = {}
    for r in result:
        host = r["hostname"]
        if host not in most_recents:
            most_recents[host] = r
        elif r["readings_time"] > most_recents[host]["readings_time"]:
            most_recents[host] = r

    return {"history": result, "most_recents": most_recents}