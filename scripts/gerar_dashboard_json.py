import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

SELLER_ORDER = [
    "Nayane", "Raquel", "Daniele", "Jose", "Raiellen", "Eduarda",
    "Lucas", "Joao", "Carla", "Alysson", "Arao", "Sara", "Ygor",
]

DEFAULT_META_INDIVIDUAL = {
    "Nayane": 135000.0,
    "Raquel": 190000.0,
    "Daniele": 190000.0,
    "Jose": 190000.0,
    "Raiellen": 225000.0,
    "Eduarda": 225000.0,
    "Lucas": 225000.0,
    "Joao": 80000.0,
    "Carla": 80000.0,
    "Alysson": 80000.0,
    "Arao": 80000.0,
    "Sara": 80000.0,
    "Ygor": 80000.0,
}


def parse_brl(value: Any) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text or text.startswith("#"):
        return 0.0

    # Remove prefixo de moeda, espaços e caracteres de controle
    text = text.replace("R$", "").replace("\u00a0", "").strip()
    negative = text.startswith("-") or (text.startswith("(") and text.endswith(")"))
    text = re.sub(r"[^0-9,\.]", "", text)
    if not text:
        return 0.0

    # Padrão pt-BR: 1.081.789,00 -> 1081789.00
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        parts = text.split(",")
        if len(parts[-1]) <= 2:
            text = text.replace(",", ".")
        else:
            text = text.replace(",", "")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", text):
        text = text.replace(".", "")

    try:
        num = float(text)
        return -num if negative else num
    except ValueError:
        return 0.0


def normalize_name(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().rstrip(",").strip()
    for target in SELLER_ORDER:
        if cleaned.lower() == target.lower():
            return target
    return None


def load_rows(input_path: Path, sheet_name: str | int | None = 0) -> list[list[Any]]:
    suffix = input_path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(input_path, header=None, dtype=str, keep_default_na=False)
        return df.values.tolist()
    if suffix in {".xlsx", ".xls"}:
        xl = pd.ExcelFile(input_path)
        target_sheet = sheet_name if sheet_name is not None else xl.sheet_names[0]
        df = pd.read_excel(xl, sheet_name=target_sheet, header=None, dtype=object)
        return df.values.tolist()
    raise ValueError(f"Formato não suportado: {input_path.suffix}")


def find_seller_blocks(rows: list[list[Any]]) -> dict[str, list[list[Any]]]:
    blocks: dict[str, list[list[Any]]] = {}
    current_seller: str | None = None
    current_rows: list[list[Any]] = []

    for row in rows:
        first_cell = row[0] if row else None
        detected = normalize_name(first_cell)
        if detected:
            if current_seller and current_rows:
                blocks[current_seller] = current_rows
            current_seller = detected
            current_rows = [row]
        elif current_seller:
            current_rows.append(row)

    if current_seller and current_rows:
        blocks[current_seller] = current_rows

    return blocks


def extract_seller_metrics(seller: str, block: list[list[Any]], forced_day: int | None = None) -> dict[str, Any]:
    daily_sales: dict[int, float] = {}
    daily_budgets: dict[int, int] = {}
    daily_orders: dict[int, int] = {}
    realizado_planilha: float | None = None
    meta_planilha: float | None = None
    ritmo_planilha: float | None = None

    for idx, row in enumerate(block):
        row_str = " | ".join(str(c) for c in row if c is not None and str(c).strip() != "")

        # Captura meta realizada e meta prevista no rodapé do bloco
        if "META REALIZADA" in row_str.upper() and idx + 1 < len(block):
            next_row = block[idx + 1]
            vals = [parse_brl(c) for c in next_row if str(c).strip() not in {"", "nan", "None"}]
            if vals:
                realizado_planilha = vals[0]
            for c in next_row:
                txt = str(c).strip()
                if "R$" in txt:
                    parsed = parse_brl(txt)
                    if parsed >= 50000:
                        meta_planilha = parsed
                        break

        if "RITMO" in row_str.upper() and idx + 1 < len(block):
            next_row = block[idx + 1]
            for c in next_row:
                txt = str(c).strip()
                if "%" in txt:
                    pct_val = parse_brl(txt.replace("%", ""))
                    if pct_val > 0:
                        ritmo_planilha = pct_val
                        break

        # Linhas diárias 1..31 (coluna 0 ou coluna 1 conforme exportação)
        day_num: int | None = None
        day_col_offset = 0
        for col_i in (0, 1):
            if col_i < len(row):
                raw_d = str(row[col_i]).strip()
                if re.fullmatch(r"(?:[1-9]|[12]\d|3[01])", raw_d):
                    day_num = int(raw_d)
                    day_col_offset = col_i
                    break

        if day_num is not None:
            # Estrutura típica: [dia, qtd, orcamentos, n_vendas, fechado, meta_prevista, meta_realizada]
            orc = int(parse_brl(row[day_col_offset + 2])) if day_col_offset + 2 < len(row) else 0
            vendas_qtd = int(parse_brl(row[day_col_offset + 3])) if day_col_offset + 3 < len(row) else 0
            fechado = parse_brl(row[day_col_offset + 4]) if day_col_offset + 4 < len(row) else 0.0
            daily_budgets[day_num] = orc
            daily_orders[day_num] = vendas_qtd
            daily_sales[day_num] = fechado

    soma_diaria = round(sum(daily_sales.values()), 2)
    realizado = realizado_planilha if (realizado_planilha and realizado_planilha > 0) else soma_diaria
    meta = meta_planilha if (meta_planilha and meta_planilha > 0) else DEFAULT_META_INDIVIDUAL.get(seller, 80000.0)

    active_days = [d for d, v in daily_sales.items() if v > 0]
    ref_day = forced_day if forced_day is not None else (max(active_days) if active_days else 0)
    venda_dia_ref = round(daily_sales.get(ref_day, 0.0), 2)

    pct = round((realizado / meta) * 100, 2) if meta > 0 else (ritmo_planilha or 0.0)
    falta = round(max(0.0, meta - realizado), 2)

    return {
        "name": seller,
        "realizado": round(realizado, 2),
        "somaDiaria": soma_diaria,
        "meta": round(meta, 2),
        "pct": pct,
        "falta": falta,
        "diaReferencia": ref_day,
        "vendaDiaReferencia": venda_dia_ref,
        "totalOrcamentos": sum(daily_budgets.values()),
        "totalVendasQtd": sum(daily_orders.values()),
        "historicoDiario": {str(d): round(daily_sales[d], 2) for d in sorted(daily_sales)},
    }


def build_dashboard_payload(
    input_path: Path,
    sheet_name: str | int | None = 0,
    dias_uteis: int = 24,
    forced_day: int | None = None,
) -> dict[str, Any]:
    rows = load_rows(input_path, sheet_name=sheet_name)
    blocks = find_seller_blocks(rows)

    sellers_raw = []
    for name in SELLER_ORDER:
        if name in blocks:
            sellers_raw.append(extract_seller_metrics(name, blocks[name], forced_day=forced_day))

    # Se o CSV/XLSX não tiver blocos individuais (ex.: resumo), aborta com mensagem clara
    if not sellers_raw:
        raise RuntimeError("Nenhum bloco de vendedor encontrado na planilha.")

    active_days_all = [
        int(d)
        for s in sellers_raw
        for d, v in s["historicoDiario"].items()
        if v > 0
    ]
    dia_ref = forced_day if forced_day is not None else (max(active_days_all) if active_days_all else 0)

    # Recalcula vendaDiaReferencia usando o mesmo dia de referência da loja
    for s in sellers_raw:
        s["diaReferencia"] = dia_ref
        s["vendaDiaReferencia"] = round(s["historicoDiario"].get(str(dia_ref), 0.0), 2)

    sellers_sorted = sorted(sellers_raw, key=lambda x: x["realizado"], reverse=True)
    for idx, s in enumerate(sellers_sorted, start=1):
        s["rank"] = idx

    total_realizado = round(sum(s["realizado"] for s in sellers_sorted), 2)
    total_meta_individual = round(sum(s["meta"] for s in sellers_sorted), 2)
    total_dia_ref = round(sum(s["vendaDiaReferencia"] for s in sellers_sorted), 2)

    meta_media = 1700000.0
    meta_diaria_ref = round(meta_media / dias_uteis)  # ~70833 para 1.7M / 24 dias úteis

    metas_loja = [
        {"id": "minima", "label": "Meta Mínima", "valor": 1500000.0},
        {"id": "media", "label": "Meta Média", "valor": 1700000.0},
        {"id": "alvo", "label": "Meta Alvo", "valor": 2000000.0},
    ]
    for m in metas_loja:
        m["pct"] = round((total_realizado / m["valor"]) * 100, 2)
        m["falta"] = round(max(0.0, m["valor"] - total_realizado), 2)

    # Série diária consolidada da loja (dias 1..31)
    serie_diaria = []
    for d in range(1, 32):
        val = round(sum(s["historicoDiario"].get(str(d), 0.0) for s in sellers_sorted), 2)
        serie_diaria.append({
            "dia": d,
            "realizado": val,
            "metaDiaria": meta_diaria_ref,
            "saldo": round(val - meta_diaria_ref, 2),
        })

    return {
        "competencia": "2026-12",
        "atualizadoEm": datetime.now(timezone.utc).isoformat(),
        "fonteArquivo": input_path.name,
        "diasUteis": dias_uteis,
        "diaReferencia": dia_ref,
        "metaDiariaReferencia": meta_diaria_ref,
        "resumoLoja": {
            "totalRealizado": total_realizado,
            "totalMetaIndividual": total_meta_individual,
            "ritmoIndividualPct": round((total_realizado / total_meta_individual) * 100, 2) if total_meta_individual else 0.0,
            "faltaMetaIndividual": round(max(0.0, total_meta_individual - total_realizado), 2),
            "vendaDiaReferencia": total_dia_ref,
            "saldoDiaReferencia": round(total_dia_ref - meta_diaria_ref, 2),
            "pctMetaDiaria": round((total_dia_ref / meta_diaria_ref) * 100, 2) if meta_diaria_ref else 0.0,
        },
        "metasLoja": metas_loja,
        "vendedores": sellers_sorted,
        "serieDiaria": serie_diaria,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera JSON do dashboard comercial a partir de XLSX/CSV.")
    parser.add_argument("--input", required=True, type=Path, help="Caminho para DEZEMBRO 2026.xlsx ou .csv")
    parser.add_argument("--output", default=Path("data/dezembro-2026.json"), type=Path, help="Arquivo JSON de saída")
    parser.add_argument("--sheet", default="0", help="Nome ou índice da aba no Excel (padrão: 0)")
    parser.add_argument("--dias-uteis", default=24, type=int, help="Dias úteis do mês (padrão: 24)")
    parser.add_argument("--dia", default=None, type=int, help="Força o dia de referência (ex.: 22)")
    args = parser.parse_args()

    sheet_param: str | int = int(args.sheet) if args.sheet.isdigit() else args.sheet
    payload = build_dashboard_payload(
        input_path=args.input,
        sheet_name=sheet_param,
        dias_uteis=args.dias_uteis,
        forced_day=args.dia,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"JSON gerado em {args.output} | Dia ref: {payload['diaReferencia']} | Total: R$ {payload['resumoLoja']['totalRealizado']:,.2f}")


if __name__ == "__main__":
    main()