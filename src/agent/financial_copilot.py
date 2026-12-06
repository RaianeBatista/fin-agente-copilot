"""Natural-language answers grounded in deterministic portfolio metrics."""

import json
from datetime import date
from decimal import Decimal

from openai import OpenAI

from src.agent.tools import get_portfolio_context
from src.config import get_openai_api_key, get_openai_model

SYSTEM_PROMPT = """\
Voce e um copiloto financeiro para analise de recebiveis.
Responda em portugues, com clareza executiva e sem inventar dados.
Use somente o contexto numerico fornecido. Informe a data de referencia e
explique a definicao de saldo vencido/taxa quando relevante. Nao prometa que
uma recomendacao de cobranca garante pagamento; trate-a como apoio a analise.
"""


def _demo_answer(context: dict, question: str) -> str:
    aging = context["aging_vencido"]
    customers = context["maiores_exposicoes_vencidas"]
    lines = [
        "Modo demonstracao (sem LLM): resumo calculado diretamente dos recebiveis.",
        f"Data de referencia: {context['data_de_referencia']}.",
        f"Saldo em aberto: R$ {Decimal(context['saldo_total_em_aberto']):,.2f}.",
        (
            f"Saldo vencido: R$ {Decimal(context['saldo_vencido']):,.2f} "
            f"({context['percentual_vencido_do_saldo_aberto']}% do saldo em aberto)."
        ),
        (
            f"Titulos vencidos: {context['titulos_vencidos']} de "
            f"{context['titulos_em_aberto']} titulos em aberto."
        ),
        "Aging: "
        + "; ".join(
            f"{bucket}: R$ {Decimal(amount):,.2f}"
            for bucket, amount in aging.items()
        )
        + ".",
    ]
    if customers:
        lines.append(
            "Maiores saldos vencidos: "
            + "; ".join(
                f"{item['cliente']} (R$ "
                f"{Decimal(item['saldo_vencido']):,.2f})"
                for item in customers
            )
            + "."
        )
    lines.append(context["limitacao"])
    lines.append(
        "Para respostas em linguagem natural personalizadas, configure "
        "OPENAI_API_KEY. Pergunta recebida: " + question
    )
    return "\n\n".join(lines)


def answer_question(question: str, as_of: date) -> str:
    if not question.strip():
        raise ValueError("A pergunta nao pode ficar vazia.")

    context = get_portfolio_context(as_of)
    api_key = get_openai_api_key()
    if not api_key:
        return _demo_answer(context, question.strip())

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=get_openai_model(),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Contexto verificado em JSON:\n"
                    + json.dumps(context, ensure_ascii=False)
                    + "\n\nPergunta: "
                    + question.strip()
                ),
            },
        ],
        temperature=0.2,
    )
    answer = response.choices[0].message.content
    if not answer:
        raise RuntimeError("O provedor de LLM retornou uma resposta vazia.")
    return answer
