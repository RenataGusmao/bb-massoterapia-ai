from datetime import date, time, timedelta

from app.core.datas import data_local
from app.database.repositories.horarios import listar_horarios

PERIODOS = {
    "MANHA": (time.min, time(12)),
    "TARDE": (time(12), time(18)),
    "NOITE": (time(18), time.max),
}
LIMITE_OPCOES_CHAT = 5


def consultar_disponibilidade_chat(dados_extraidos: dict[str, str]) -> dict:
    dia = resolver_data_referencia(
        dados_extraidos.get("referencia_data"),
        dados_extraidos.get("data_especifica")
    )

    periodo = PERIODOS.get(dados_extraidos.get("periodo"))
    hora_pedida = dados_extraidos.get("hora")

    horarios = listar_horarios(
        apenas_disponiveis=True,
        dia=dia
    )

    horarios = [
        h for h in horarios
        if h.get("disponivel")
        and (
            periodo is None
            or periodo[0] <= time.fromisoformat(
                str(h["hora_inicio"])
            ) < periodo[1]
        )
        and (
            hora_pedida is None
            or time.fromisoformat(
                str(h["hora_inicio"])
            ).strftime("%H:%M") == hora_pedida
        )
    ]

    opcoes = [
        {
            "indice": i,
            "horario_id": str(h["id"]),
            "massoterapeuta_id": None,
            "massoterapeuta_nome": None,
            "data": str(h["data"]),
            "hora_inicio": str(h["hora_inicio"]),
            "hora_fim": str(h["hora_fim"])
        }
        for i, h in enumerate(
            horarios[:LIMITE_OPCOES_CHAT], 1
        )
    ]

    return {
        "data_resolvida": dia.isoformat(),
        "opcoes": opcoes,
        "total_encontrado": len(horarios)
    }



def resolver_data_referencia(
    referencia_data: str | None,
    data_especifica: str | None = None
) -> date:

    hoje = data_local()

    # Prioriza a data específica informada pelo usuário
    if data_especifica:
        return date.fromisoformat(data_especifica)

    if referencia_data == "AMANHA":
        return hoje + timedelta(days=1)

    if referencia_data in (None, "HOJE"):
        return hoje

    dias = {
        "SEGUNDA": 0,
        "TERCA": 1,
        "QUARTA": 2,
        "QUINTA": 3,
        "SEXTA": 4,
        "SABADO": 5,
        "DOMINGO": 6,
    }

    alvo = dias.get(referencia_data)

    if alvo is None:
        return hoje

    distancia = (alvo - hoje.weekday()) % 7

    return hoje + timedelta(days=distancia or 7)