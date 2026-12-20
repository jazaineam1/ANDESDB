"""Planifica una publicación sin leer secretos ni descifrar archivos."""
import argparse
import json
import os
import re
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Bogota")
SESSION_RE = re.compile(r"[1-9][0-9]{0,2}")
HOUR_RE = re.compile(r"[0-9]{2}:[0-9]{2}")


def plan(root, now, event, session="", publish=False):
    """Nunca selecciona una solución futura; atrasadas solo por acción manual."""
    if now.tzinfo is None:
        raise ValueError("La fecha de corte requiere zona horaria.")
    now = now.astimezone(TZ)
    if session and SESSION_RE.fullmatch(session) is None:
        raise ValueError("Sesión inválida: solo entero positivo de hasta 3 dígitos.")
    if event not in ("schedule", "workflow_dispatch"):
        raise ValueError("Disparador no permitido.")
    if event == "schedule" and (session or publish):
        raise ValueError("Una ejecución programada no usa parámetros manuales.")
    if publish and not session:
        raise ValueError("Publicación manual requiere una sesión explícita.")
    manifest = json.loads((root / "assets/learning/learning-plan.json").read_text(encoding="utf-8"))
    rows = []
    for n, info in manifest["sesiones"].items():
        sol = info.get("solucion", {})
        if sol.get("modo") != "programada":
            continue
        if SESSION_RE.fullmatch(n) is None:
            raise ValueError("Identificador de sesión inválido en el plan.")
        if sol.get("zona") != "America/Bogota":
            raise ValueError(f"S{n}: zona horaria distinta de Bogotá.")
        hour = sol.get("publicar", "")
        if not isinstance(hour, str) or HOUR_RE.fullmatch(hour) is None:
            raise ValueError(f"S{n}: hora inválida.")
        when = datetime.combine(date.fromisoformat(info["fecha"]), time.fromisoformat(hour), TZ)
        if when.time() < time(20):
            raise ValueError(f"S{n}: publicación anterior a las 20:00.")
        target = root / "Scripts" / f"S{n}-solucion.sql"
        source = root / "soluciones_cifradas" / f"S{n}.sql.enc"
        valid_target = target.is_file() and not target.is_symlink() and target.stat().st_size > 0
        valid_source = source.is_file() and not source.is_symlink() and source.stat().st_size > 0
        if valid_target:
            status = "publicada"
        elif target.exists() or target.is_symlink():
            status = "destino_invalido"
        elif when > now:
            status = "futura"
        elif not valid_source:
            status = "bloqueada_sin_cifrado"
        elif when.date() < now.date():
            status = "vencida_requiere_aprobacion"
        else:
            status = "lista_hoy"
        rows.append({"session": n, "fecha": when.isoformat(), "status": status})
    rows.sort(key=lambda r: (r["fecha"], int(r["session"])))
    if session and not any(r["session"] == session for r in rows):
        raise ValueError("La sesión indicada no tiene publicación programada.")
    chosen = []
    if event == "schedule":
        chosen = [r["session"] for r in rows if r["status"] == "lista_hoy"]
    elif publish:
        target = next(r for r in rows if r["session"] == session)
        if target["status"] in ("lista_hoy", "vencida_requiere_aprobacion"):
            chosen = [session]
        elif target["status"] != "publicada":
            raise ValueError(f"S{session}: publicación rechazada ({target['status']}).")
    return rows, chosen


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--event", choices=["schedule", "workflow_dispatch"], required=True)
    p.add_argument("--session", default="")
    p.add_argument("--publish", action="store_true")
    args = p.parse_args()
    rows, chosen = plan(args.root, datetime.now(TZ), args.event, args.session, args.publish)
    lines = ["### Estado de publicación (Bogotá)", "", "| Sesión | Programada (ISO) | Estado |", "|---|---|---|"]
    lines.extend(f"| S{r['session']} | {r['fecha']} | {r['status']} |" for r in rows)
    lines.append("")
    lines.append("Selección para publicar: " + (", ".join(chosen) or "ninguna (no-op)"))
    summary = "\n".join(lines) + "\n"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("sessions=" + " ".join(chosen) + "\n")
    if any(r["status"].startswith(("vencida_", "bloqueada_", "destino_")) for r in rows):
        print("::warning::Hay soluciones pendientes/bloqueadas; revisar resumen. No se recuperan por cron.")


if __name__ == "__main__":
    main()
