from datetime import datetime
import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse

import db
from util import summarize_context

router = APIRouter()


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
    Get the full transcription for a specific emergency, ordered chronologically by `start_time`.

    Args:
        id_emergencia (int): The ID of the emergency session.

    Returns:
        dict: A dictionary containing the chronological list of transcript segments.

    Example response:
    ```json
    {
      "transcripts": [
        {
          "actor": "Atendente",
          "text": "Corpo de Bombeiros, em que posso ajudar?",
          "transcription_time": 1765891200.42,
          "audio_time": "2026-12-16T11:00:00"
        },
        {
          "actor": "Solicitante",
          "text": "Um motoqueiro caiu aqui na BR-100.",
          "transcription_time": 1765891205.18,
          "audio_time": "2026-12-16T11:00:03"
        }
      ]
    }
    ```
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


@router.get("/get_all_inference_results/", response_class=JSONResponse)
def get_all_inference_results(id_emergencia: int) -> dict:
    """
    Get all consolidated inference results for a specific emergency.

    Args:
        id_emergencia (int): The ID of the emergency session.

    Returns:
        dict: Consolidated NER entities, risk classifications, brief description,
        ranked initial natures, involvements, and full transcript.
        Fields without extracted values may be omitted or contain an empty list `[]`.

    Example response:
    ```json
    {
      "rua_ou_logradouro": [
        { "value": "BR-100", "points": 34.0105 }
      ],
      "numero": [
        { "value": "677", "points": 33.3295 }
      ],
      "bairro": [
        { "value": "Jardim Maravilha", "points": 44.9395 }
      ],
      "municipio": [
        { "value": "Brasília", "points": 44.9395 }
      ],
      "complemento": [
        { "value": "Apartamento 27", "points": 29.937 }
      ],
      "ponto_de_referencia": [
        { "value": "Igreja São Miguel", "points": 30.4605 },
        { "value": "Igreja Católica", "points": 27.034 }
      ],
      "nome_do_solicitante": [
        { "value": "Pedro Paulo", "points": 34.2685 }
      ],
      "setor_ou_via_df": [
        { "value": "Asa Norte", "points": 41.2 }
      ],
      "quadra_df": [
        { "value": "706", "points": 39.8 }
      ],
      "bloco_ou_conjunto_df": [
        { "value": "Bloco B", "points": 35.1 }
      ],
      "lote_df": [],
      "regiao_administrativa_df": [
        { "value": "Plano Piloto", "points": 42.0 }
      ],
      "Fato Ocorrendo Neste Momento ?": 1.0,
      "Autor Do Fato No Local ?": 0.0,
      "Autor Do Fato Armado ?": 0.0,
      "Feridos Com Risco de Morte ?": 1.0,
      "Risco De Tumulto ?": 0.0,
      "Lei Maria da Penha ?": 0.0,
      "descricao_breve": [
        {
          "value": "Motoqueiro sofreu queda na BR-100, está consciente e respira, com dor intensa.",
          "points": 12.5
        }
      ],
      "outras_observacoes": [
        {
          "value": "Capacete foi removido na queda.",
          "points": 12.5
        }
      ],
      "natureza_inicial": [
        { "value": "Acidente de Trânsito Com Vítima", "points": 37.5 },
        { "value": "Queda de Motocicleta", "points": 25.2331 }
      ],
      "envolvimentos": {
        "Pedro Paulo": { "Comunicante": 0.92 },
        "Vicente": { "Vítima": 0.88 }
      },
      "transcricao": "Atendente: Corpo de Bombeiros, em que posso ajudar?\\nSolicitante: Um motoqueiro caiu aqui na BR-100..."
    }
    ```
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
    """
    Get inference server metrics history and the most recent reading per host.

    Returns:
        dict: Full list of metric rows in `history` and the latest entry per hostname in `most_recents`.

    Example response:
    ```json
    {
      "history": [
        {
          "id": 1,
          "readings_time": 1765891200.0,
          "hostname": "172.20.0.14",
          "server_type": "VLLM",
          "inference_type": "INTERPRETATION",
          "metrics_dict": {
            "gpu_utilization": 42.5,
            "requests_running": 1.0
          }
        }
      ],
      "most_recents": {
        "172.20.0.14": {
          "id": 1,
          "readings_time": 1765891200.0,
          "hostname": "172.20.0.14",
          "server_type": "VLLM",
          "inference_type": "INTERPRETATION",
          "metrics_dict": {
            "gpu_utilization": 42.5,
            "requests_running": 1.0
          }
        }
      }
    }
    ```
    """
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