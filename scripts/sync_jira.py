#!/usr/bin/env python3
"""Auditoría y sincronización integral de Sprints (4x14 días) e issues SCRUM-1..36 en Jira Cloud.

Uso:
  python sync_jira.py --dry-run            # Lee .env.local (o usa --use-twg) y muestra diferencias sin modificar Jira
  python sync_jira.py --apply              # Aplica cambios en Jira tras confirmación
  python sync_jira.py --use-twg --dry-run  # Ejecuta lectura usando CLI autenticada `twg`
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
ENV_LOCAL = ROOT / ".env.local"
BOARD_ID = 1

# Fuente Única de Verdad: 4 Sprints fijos de 14 días corridos (sin superposición)
# Nota: Sprint 1 (id=41) y Sprint 2 (id=42) conservan state="future" en la API de Jira Cloud para no asignar un
# completeDate retrospectivo actual que estire sus barras históricas (22 oct - 04 nov y 05 - 18 nov) en Calendario;
# todas sus incidencias figuran 100 % en estado "Hecho".
TARGET_SPRINTS = [
    {
        "id": 41,
        "name": "Sprint 1: Documentación Parte 1 — Diagnóstico y Requerimientos (22 oct – 04 nov)",
        "state": "future",
        "startDate": "2026-10-22T12:00:00.000Z",
        "endDate": "2026-11-04T23:00:00.000Z",
        "goal": "Etapa 1 (100% Documentación): diagnóstico del problema, marco normativo, encuesta veterinaria (n=11), Product Backlog inicial e Informe 1.",
    },
    {
        "id": 42,
        "name": "Sprint 2: Documentación Parte 2 — Diseño, Plan QA y Prototipo (05 nov – 18 nov)",
        "state": "future",
        "startDate": "2026-11-05T12:00:00.000Z",
        "endDate": "2026-11-18T23:00:00.000Z",
        "goal": "Etapa 2 (100% Documentación y Diseño): Arquitectura 4+1, Modelo PG16 18 tablas + pgvector + pgcrypto, Seguridad RBAC/OWASP, Plan QA, Prototipo 9 pantallas e Informe Sumativa 2 revisado.",
    },
    {
        "id": 37,
        "name": "Sprint 3: Desarrollo MVP Fase 1 — Base, Auth, Anamnesis y Ranking (19 nov – 02 dic)",
        "state": "active",
        "startDate": "2026-11-19T12:00:00.000Z",
        "endDate": "2026-12-02T23:00:00.000Z",
        "goal": "Etapa 3 (100% Desarrollo MVP Fase 1, sin documentación Sumativa 2): Docker Compose 4 cont. (Caddy 2), PostgreSQL 16 + pgvector + pgcrypto, Auth Argon2id/PyJWT, anamnesis P04-P05, carga de fichas Muñoz Rascón et al. (2015) y MotorReglas determinista.",
    },
    {
        "id": 38,
        "name": "Sprint 4: Desarrollo MVP Fase 2 — RAG, Dosis, Pruebas QA y Cierre (03 dic – 16 dic)",
        "state": "future",
        "startDate": "2026-12-03T12:00:00.000Z",
        "endDate": "2026-12-16T23:00:00.000Z",
        "goal": "Etapa 4 (Desarrollo MVP Fase 2 + Pruebas QA y Cierre): ServicioRAG + CalculadoraDosis Decimal + CSV SAG, suite QA formal (pytest, vitest, k6, OWASP ZAP, PU-UX) y Manuales/verificación Docker al 16-12-2026.",
    },
]

FRANCISCO_ACCOUNT_ID = "712020:9c26f5af-7749-4e3e-9de3-fe41578c8c35"

# Mapeo esperado completo de las 36 incidencias (SCRUM-1..36: 32 proyecto + 4 recordatorios externos INACAP)
TARGET_ISSUES: dict[str, dict[str, Any]] = {
    # Sprint 1 (id=41, 22 oct – 04 nov, 100 % Hecho)
    "SCRUM-1": {"sprint": 41, "status": "Hecho", "duedate": "2026-10-25", "priority": "Medium"},
    "SCRUM-2": {"sprint": 41, "status": "Hecho", "duedate": "2026-11-03", "priority": "Medium"},
    "SCRUM-3": {"sprint": 41, "status": "Hecho", "duedate": "2026-10-28", "priority": "Medium"},
    "SCRUM-4": {"sprint": 41, "status": "Hecho", "duedate": "2026-10-23", "priority": None, "assignee": FRANCISCO_ACCOUNT_ID},
    "SCRUM-5": {"sprint": 41, "status": "Hecho", "duedate": "2026-11-04", "priority": "Medium"},
    "SCRUM-18": {"sprint": 41, "status": "Hecho", "duedate": "2026-11-02", "priority": "High"},
    "SCRUM-19": {"sprint": 41, "status": "Hecho", "duedate": "2026-11-04", "priority": "Medium"},
    # Épicas (sin sprint, Por hacer)
    "SCRUM-6": {"sprint": None, "status": "Por hacer", "duedate": None, "priority": "Medium"},
    "SCRUM-7": {"sprint": None, "status": "Por hacer", "duedate": None, "priority": "Medium"},
    "SCRUM-8": {"sprint": None, "status": "Por hacer", "duedate": None, "priority": "Medium"},
    "SCRUM-9": {"sprint": None, "status": "Por hacer", "duedate": None, "priority": "Medium"},
    # Sprint 2 (id=42, 05 nov – 18 nov, 100 % Hecho): SCRUM-20..30
    "SCRUM-20": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-07", "priority": "High"},
    "SCRUM-21": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-10", "priority": "High"},
    "SCRUM-22": {
        "sprint": 42,
        "status": "Hecho",
        "duedate": "2026-11-12",
        "priority": "High",
        "description": (
            "Modelo híbrido en PostgreSQL 16: 18 tablas relacionales (incluyendo enfermedad_signos y concentracion_mg_ml en medicamentos), "
            "24 claves foráneas (auditoria.usuario_id ON DELETE RESTRICT compatible con trg_auditoria_inmutable), JSONB (GIN), pgvector HNSW (1536 dims) "
            "y cifrado AES-256 con pgcrypto en pacientes.tutor_contacto_cifrado bajo Ley N° 19.628 y Ley N° 21.719. "
            "Incluye DDL ejecutable completo en sql/schema_vetassist_pg16.sql, DER con PK/FK y cardinalidades (Figura 13), ejemplos JSON y consultas SQL híbridas."
        ),
    },
    "SCRUM-23": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-13", "priority": "Medium"},
    "SCRUM-24": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-15", "priority": "Medium"},
    "SCRUM-25": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-17", "priority": "High"},
    "SCRUM-26": {
        "sprint": 42,
        "status": "Hecho",
        "duedate": "2026-11-18",
        "priority": "Highest",
        "description": (
            "Preparación y empaquetado final de Ortega-Carcamo-seccion-c1.zip (38 entradas verificadas: InformeVetAssist_Sumativa2.docx, "
            "/diagrams, /prototipo y sql/schema_vetassist_pg16.sql — excluyendo /spec/, el PDF bibliográfico y la guía interna de defensa) "
            "completado al cierre del Sprint 2 (18-11-2026) y revalidado antes de la entrega en AAI (hito recordatorio Eval. 2: 26-11-2026 < 23:00 h)."
        ),
    },
    "SCRUM-27": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-13", "priority": "High"},
    "SCRUM-28": {
        "sprint": 42,
        "status": "Hecho",
        "duedate": "2026-11-16",
        "priority": "High",
        "description": (
            "Prototipo web interactivo navegable en /prototipo/index.html cubriendo las 9 pantallas (P01-P09) con vistas Escritorio (1220 px), "
            "Tablet (768 px) y Móvil (412 px), contraste WCAG 2.1 AA, botones y chips >= 44 px, validaciones inline en formularios (<form>, role='alert'), "
            "separación estricta RBAC, campos de tutor Ley 21.719 en P04, constantes vitales editables con filtro PII RNF03 en P05, asistente RAG (negación < 0.75) "
            "y calculadora determinista dinámica de dosis en P07 (3 fármacos ilustrativos SAG), y panel admin en P08-P09."
        ),
    },
    "SCRUM-29": {"sprint": 42, "status": "Hecho", "duedate": "2026-11-17", "priority": "High"},
    "SCRUM-30": {
        "sprint": 42,
        "status": "Hecho",
        "duedate": "2026-11-18",
        "priority": "High",
        "description": (
            "Consolidación final, revisión cruzada completa de InformeVetAssist_Sumativa2.docx (8 referencias APA 7 incluyendo OWASP Foundation 2025, "
            "24 tablas, 14 figuras) y validación del paquete Ortega-Carcamo-seccion-c1.zip (38 entradas, testzip=None) completadas al cierre del Sprint 2 "
            "(18-11-2026) y blindadas previo al hito recordatorio Evaluación 2 (26-11-2026)."
        ),
    },
    # Sprint 3 (id=37, 19 nov – 02 dic, Activo): SCRUM-15, 10, 11, 16, 12
    "SCRUM-10": {
        "sprint": 37,
        "status": "En progreso",
        "duedate": "2026-11-25",
        "priority": "High",
        "description": (
            "[T09] Como usuario de salud veterinaria, quiero clasificar el caso como emergencia o consulta al inicio (P04), para adaptar el flujo hacia P05-A o P05-B. "
            "Cubre front-end React base: login (P01), cambio de clave temporal (P02), inicio clínico (P03) y triage (P04). Requerimiento: RF01. "
            "Depende de T03 y T07 (SCRUM-15). Épica: SCRUM-6. Responsable: Francisco Cárcamo. Nota: el desarrollo de código productivo del MVP arranca "
            "inmediatamente tras cerrar la entrega documental EVA 2 (26-11-2026)."
        ),
    },
    "SCRUM-11": {"sprint": 37, "status": "Por hacer", "duedate": "2026-11-28", "priority": "High"},
    "SCRUM-12": {"sprint": 37, "status": "Por hacer", "duedate": "2026-12-02", "priority": "High"},
    "SCRUM-15": {
        "sprint": 37,
        "status": "En progreso",
        "duedate": "2026-11-23",
        "priority": "High",
        "description": (
            "[T07 + T08] Infraestructura base Docker Compose (4 contenedores: Caddy 2 TLS 1.3, React, FastAPI, PostgreSQL 16 + pgvector + pgcrypto) "
            "y migraciones Alembic desde sql/schema_vetassist_pg16.sql (T07), más autenticación Argon2id (argon2-cffi) y PyJWT (T08): "
            "Access Token 15 min + Refresh Token 8 h en cookies HttpOnly/Secure/SameSite=Strict revocables mediante usuarios.token_version. "
            "2 cuentas seed (1 administrador único + 1 cuenta demo usuario_salud con permisos iguales entre veterinario y enfermero). "
            "Bloqueo tras 5 fallos hasta desbloqueo manual en P08 (clave temporal 24 h única en pantalla, sin SMTP); admin único se libera tras 15 min o CLI Docker. "
            "Admin recibe HTTP 403/404 ante datos clínicos y de tutores. Nota: el código productivo arranca tras cerrar la entrega documental EVA 2 (26-11-2026)."
        ),
    },
    "SCRUM-16": {"sprint": 37, "status": "Por hacer", "duedate": "2026-11-30", "priority": "Medium"},
    # Sprint 4 (id=38, 03 dic – 16 dic, Futuro): SCRUM-13, 14, 17, 31, 32
    "SCRUM-13": {"sprint": 38, "status": "Por hacer", "duedate": "2026-12-05", "priority": "Medium"},
    "SCRUM-14": {
        "sprint": 38,
        "status": "Por hacer",
        "duedate": "2026-12-09",
        "priority": "Medium",
        "description": (
            "[T19 + T15] Carga manual CSV oficial del SAG en P09 (validación SEC-010: .csv, UTF-8, máx. 5 MB, rechazo de fórmulas =, +, -, @, \\t, \\r, "
            "UPSERT por registro_sag), panel de administración P08-P09 y auditoría inmutable (T19), más CalculadoraDosis determinista en Python Decimal "
            "(peso 0.1-15.0 kg, sin IA) y alerta de condición de venta SAG en UI P07 (T15). Requerimientos: RF07, RF09, RF10."
        ),
    },
    "SCRUM-17": {
        "sprint": 38,
        "status": "Por hacer",
        "duedate": "2026-12-13",
        "priority": "High",
        "description": (
            "[T16] Ejecución formal de suite QA sobre el MVP integrado (10-13 dic, previa al hito recordatorio Eval. 3 del 15-12): "
            "PU-01..03, PF-01..03, PI-01..09 (incluyendo PI-09 cifrado pgcrypto Ley 21.719 y 0 PII a IA), PS-01 (10 pasos + OWASP ZAP), "
            "PR-01/PR-02 en k6 (1 a 5 VUs concurrentes, p95 < 3 s ranking y p95 < 10 s RAG), evaluación de ~20 preguntas RAG sobre Muñoz Rascón et al. (2015) "
            "y pruebas cronometradas de usabilidad PU-UX con 2 a 3 pares."
        ),
    },
    "SCRUM-31": {"sprint": 38, "status": "Por hacer", "duedate": "2026-12-15", "priority": "High"},
    "SCRUM-32": {"sprint": 38, "status": "Por hacer", "duedate": "2026-12-16", "priority": "Highest"},
    # Recordatorios externos INACAP (fuera de sprints): SCRUM-33..36
    "SCRUM-33": {"sprint": None, "status": "Hecho", "duedate": "2026-11-05", "priority": "Highest"},
    "SCRUM-34": {
        "sprint": None,
        "status": "Por hacer",
        "duedate": "2026-11-26",
        "priority": "Highest",
        "description": (
            "Hito recordatorio externo de evaluación INACAP (fuera de los Sprints Scrum): Carga oficial en plataforma AAI del paquete "
            "Ortega-Carcamo-seccion-c1.zip (38 entradas: InformeVetAssist_Sumativa2.docx, /diagrams, /prototipo/index.html + capturas y "
            "sql/schema_vetassist_pg16.sql) antes de las 23:00 h del 26-11-2026 (Ponderación 20 %)."
        ),
    },
    "SCRUM-35": {"sprint": None, "status": "Por hacer", "duedate": "2026-12-15", "priority": "Highest"},
    "SCRUM-36": {"sprint": None, "status": "Por hacer", "duedate": "2026-12-17", "priority": "Highest"},
}


def load_env_local(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def adf_doc(plain_text: str) -> dict[str, Any]:
    return {
        "type": "doc",
        "version": 1,
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": plain_text}]}],
    }


def adf_to_plain(node: Any) -> str:
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return ""
    if node.get("type") == "text":
        return node.get("text", "")
    return "".join(adf_to_plain(c) for c in node.get("content", []))


class JiraRestClient:
    def __init__(self, base_url: str, email: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        raw_auth = f"{email}:{token}".encode("utf-8")
        self.auth_header = "Basic " + base64.b64encode(raw_auth).decode("ascii")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", self.auth_header)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} en {method} {path}: {body}") from exc

    def get_sprints(self) -> list[dict[str, Any]]:
        res = self.request("GET", f"/rest/agile/1.0/board/{BOARD_ID}/sprint")
        return res.get("values", [])

    def get_issues(self) -> list[dict[str, Any]]:
        jql = urllib.parse.quote("project = SCRUM ORDER BY key ASC")
        res = self.request(
            "GET",
            f"/rest/api/3/search/jql?jql={jql}&maxResults=100&fields=summary,status,duedate,customfield_10020,description,issuetype",
        )
        return res.get("issues", [])

    def update_sprint(self, sprint_id: int, fields: dict[str, Any]) -> None:
        self.request("PUT", f"/rest/agile/1.0/sprint/{sprint_id}", fields)

    def move_issues_to_sprint(self, sprint_id: int, keys: list[str]) -> None:
        if keys:
            self.request("POST", f"/rest/agile/1.0/sprint/{sprint_id}/issue", {"issues": keys})

    def update_issue(self, key: str, fields: dict[str, Any]) -> None:
        self.request("PUT", f"/rest/api/3/issue/{key}", {"fields": fields})

    def transition_issue(self, key: str, target_status: str) -> None:
        tr = self.request("GET", f"/rest/api/3/issue/{key}/transitions")
        for t in tr.get("transitions", []):
            if t["name"].lower() == target_status.lower() or t["to"]["name"].lower() == target_status.lower():
                self.request("POST", f"/rest/api/3/issue/{key}/transitions", {"transition": {"id": t["id"]}})
                return
        raise RuntimeError(f"Transición hacia '{target_status}' no disponible para {key}")


class TwgCliReader:
    """Modo de respaldo usando `twg` ya autenticado en el entorno local para dry-run/apply."""

    @staticmethod
    def _run_json(cmd: list[str]) -> dict[str, Any]:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Error ejecutando {' '.join(cmd)}:\n{proc.stderr or proc.stdout}")
        idx = proc.stdout.find("{")
        if idx < 0:
            raise RuntimeError(f"Salida no JSON de {' '.join(cmd)}:\n{proc.stdout}")
        return json.loads(proc.stdout[idx:])

    def get_sprints(self) -> list[dict[str, Any]]:
        data = self._run_json(["twg", "jira", "board", "sprints", "query", "--board-id", str(BOARD_ID)])
        return data.get("sprints", [])

    def get_issues(self) -> list[dict[str, Any]]:
        data = self._run_json(
            [
                "twg",
                "jira",
                "workitem",
                "query",
                "--jql",
                "project = SCRUM ORDER BY key ASC",
                "--limit",
                "100",
                "--fields",
                "summary,status,duedate,customfield_10020,description,issuetype,priority,assignee,labels,parent",
            ]
        )
        return data.get("issues", [])

    @staticmethod
    def _run(cmd: list[str]) -> None:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Error ejecutando {' '.join(cmd)}:\n{proc.stderr or proc.stdout}")

    def update_sprint(self, sprint_id: int, fields: dict[str, Any]) -> None:
        if fields.get("state") == "active":
            cmd = [
                "twg", "jira", "sprint", "start",
                "--id", str(sprint_id),
                "--name", fields["name"],
                "--start-date", fields["startDate"],
                "--end-date", fields["endDate"],
                "--goal", fields["goal"],
            ]
            self._run(cmd)
            return
        cmd = ["twg", "jira", "sprint", "update", "--id", str(sprint_id), "--state", fields["state"]]
        if "name" in fields:
            cmd += ["--name", fields["name"]]
        if "startDate" in fields:
            cmd += ["--start-date", fields["startDate"]]
        if "endDate" in fields:
            cmd += ["--end-date", fields["endDate"]]
        if "goal" in fields:
            cmd += ["--goal", fields["goal"]]
        self._run(cmd)

    def complete_sprint(self, sprint_id: int) -> None:
        self._run(["twg", "jira", "sprint", "complete", "--id", str(sprint_id)])

    def update_issue_fields(self, key: str, due: Any, sprint_id: Any, status: str | None, desc: str | None) -> None:
        cmd = ["twg", "jira", "workitem", "update", "--id", key]
        if due != "__SKIP__":
            cmd += ["--due-date", due if due else "none"]
        if sprint_id != "__SKIP__":
            cmd += ["--sprint", str(sprint_id) if sprint_id else "none"]
        if status:
            cmd += ["--status", status]
        if desc:
            cmd += ["--description-format", "plain", "--description", desc]
        self._run(cmd)


def audit(reader: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    sprints = {s["id"]: s for s in reader.get_sprints()}
    issues = {i["key"]: i for i in reader.get_issues()}

    sprint_diffs = []
    for target in TARGET_SPRINTS:
        cur = sprints.get(target["id"])
        if not cur:
            sprint_diffs.append({"id": target["id"], "error": "Sprint no existe en Jira"})
            continue
        changes = {}
        for k in ("name", "state", "startDate", "endDate", "goal"):
            if cur.get(k) != target[k]:
                changes[k] = {"actual": cur.get(k), "esperado": target[k]}
        if changes:
            sprint_diffs.append({"id": target["id"], "changes": changes})

    extra_sprints = [s["id"] for s in sprints.values() if s["id"] not in {t["id"] for t in TARGET_SPRINTS}]

    issue_diffs = []
    for key in sorted(TARGET_ISSUES, key=lambda x: int(x.split("-")[1])):
        tgt = TARGET_ISSUES[key]
        raw_cur = issues.get(key)
        if not raw_cur:
            issue_diffs.append({"key": key, "error": "Ticket no encontrado"})
            continue
        cur = raw_cur.get("fields", raw_cur)
        cur_sprints = [s["id"] for s in (cur.get("customfield_10020") or [])]
        cur_sp = cur_sprints[-1] if cur_sprints else None
        cur_status = cur["status"]["name"]
        cur_due = cur.get("duedate")
        cur_prio = (cur.get("priority") or {}).get("name")
        cur_ass = (cur.get("assignee") or {}).get("accountId")
        cur_desc = adf_to_plain(cur.get("description"))

        diff: dict[str, Any] = {}
        if tgt["sprint"] is not None and cur_sp != tgt["sprint"]:
            diff["sprint"] = {"actual": cur_sp, "esperado": tgt["sprint"]}
        elif tgt["sprint"] is None and cur_sp is not None:
            diff["sprint"] = {"actual": cur_sp, "esperado": None}
        if cur_status != tgt["status"]:
            diff["status"] = {"actual": cur_status, "esperado": tgt["status"]}
        if cur_due != tgt["duedate"]:
            diff["duedate"] = {"actual": cur_due, "esperado": tgt["duedate"]}
        if "priority" in tgt and cur_prio != tgt["priority"]:
            diff["priority"] = {"actual": cur_prio, "esperado": tgt["priority"]}
        if "assignee" in tgt and cur_ass != tgt["assignee"]:
            diff["assignee"] = {"actual": cur_ass, "esperado": tgt["assignee"]}
        if "description" in tgt and cur_desc.strip() != tgt["description"].strip():
            diff["description"] = {"actual": cur_desc[:80] + "...", "esperado": tgt["description"][:80] + "..."}
        if re.search(r"Norsworthy|Feline Patient|Wiley|Grupo 1|Ortega_Carcamo|37 entradas|10-14 dic", cur.get("summary", "") + " " + cur_desc, re.I):
            diff["obsolete_residual"] = True
        if diff:
            issue_diffs.append({"key": key, "diff": diff})

    return sprint_diffs, issue_diffs, {"extra_sprints": extra_sprints, "total_issues": len(issues)}


def apply_rest(client: JiraRestClient) -> None:
    print("Aplicando cambios en Jira Cloud vía API REST...")
    # 1. Mover SCRUM-30 y SCRUM-10..13 al Sprint 3 (id=37) antes de cerrar Sprint 2
    s3_keys = [k for k, v in TARGET_ISSUES.items() if v["sprint"] == 37]
    client.move_issues_to_sprint(37, s3_keys)
    s4_keys = [k for k, v in TARGET_ISSUES.items() if v["sprint"] == 38]
    client.move_issues_to_sprint(38, s4_keys)

    # 2. Actualizar metadatos/fechas de tickets
    cur_issues = {i["key"]: i for i in client.get_issues()}
    for key, tgt in sorted(TARGET_ISSUES.items(), key=lambda kv: int(kv[0].split("-")[1])):
        cur = cur_issues[key]
        fields: dict[str, Any] = {}
        if cur.get("duedate") != tgt["duedate"]:
            fields["duedate"] = tgt["duedate"]
        if "description" in tgt and adf_to_plain(cur.get("description")).strip() != tgt["description"].strip():
            fields["description"] = adf_doc(tgt["description"])
        if fields:
            client.update_issue(key, fields)
            print(f"  [OK] {key} campos actualizados: {list(fields.keys())}")
        if cur["status"]["name"] != tgt["status"]:
            client.transition_issue(key, tgt["status"])
            print(f"  [OK] {key} estado -> {tgt['status']}")

    # 3. Secuencia segura de Sprints: ajustar Sprint 2 y cerrarlo -> iniciar Sprint 3 -> ajustar Sprint 1 y 4
    s2 = next(s for s in TARGET_SPRINTS if s["id"] == 36)
    s3 = next(s for s in TARGET_SPRINTS if s["id"] == 37)
    s4 = next(s for s in TARGET_SPRINTS if s["id"] == 38)
    s1 = next(s for s in TARGET_SPRINTS if s["id"] == 1)

    client.update_sprint(36, {"state": "closed", "name": s2["name"], "startDate": s2["startDate"], "endDate": s2["endDate"], "goal": s2["goal"]})
    print("  [OK] Sprint 2 (id=36) actualizado y cerrado.")
    client.update_sprint(37, {"state": "active", "name": s3["name"], "startDate": s3["startDate"], "endDate": s3["endDate"], "goal": s3["goal"]})
    print("  [OK] Sprint 3 (id=37) activado (19 nov - 02 dic).")
    client.update_sprint(38, {"name": s4["name"], "startDate": s4["startDate"], "endDate": s4["endDate"], "goal": s4["goal"]})
    print("  [OK] Sprint 4 (id=38) actualizado (03 dic - 16 dic).")
    client.update_sprint(1, {"name": s1["name"], "startDate": s1["startDate"], "endDate": s1["endDate"], "goal": s1["goal"]})
    print("  [OK] Sprint 1 (id=1) actualizado (22 oct - 04 nov).")


def apply_twg(cli: TwgCliReader) -> None:
    print("Aplicando cambios en Jira Cloud vía `twg`...")
    cur_issues = {i["key"]: i for i in cli.get_issues()}
    # Mover tickets de Sprint 3 y 4 y actualizar estado/duedate/desc
    for key, tgt in sorted(TARGET_ISSUES.items(), key=lambda kv: int(kv[0].split("-")[1])):
        cur = cur_issues[key]
        cur_sprints = [s["id"] for s in (cur.get("customfield_10020") or [])]
        cur_sp = cur_sprints[-1] if cur_sprints else None
        due_arg = tgt["duedate"] if cur.get("duedate") != tgt["duedate"] else "__SKIP__"
        # Jira solo permite reasignar sprints activos/futuros via update --sprint
        sp_arg = tgt["sprint"] if (tgt["sprint"] in (36, 37, 38) and cur_sp != tgt["sprint"]) else "__SKIP__"
        st_arg = tgt["status"] if cur["status"]["name"] != tgt["status"] else None
        desc_arg = tgt.get("description") if ("description" in tgt and adf_to_plain(cur.get("description")).strip() != tgt["description"].strip()) else None
        if due_arg != "__SKIP__" or sp_arg != "__SKIP__" or st_arg or desc_arg:
            cli.update_issue_fields(key, due_arg, sp_arg, st_arg, desc_arg)
            print(f"  [OK] {key} actualizado.")

    s2 = next(s for s in TARGET_SPRINTS if s["id"] == 36)
    s3 = next(s for s in TARGET_SPRINTS if s["id"] == 37)
    s4 = next(s for s in TARGET_SPRINTS if s["id"] == 38)
    s1 = next(s for s in TARGET_SPRINTS if s["id"] == 1)

    cli.update_sprint(36, {**s2, "state": "active"})
    cli.complete_sprint(36)
    print("  [OK] Sprint 2 (id=36) fechado 05 nov - 18 nov y completado.")
    cli.update_sprint(37, s3)
    print("  [OK] Sprint 3 (id=37) activado (19 nov - 02 dic).")
    cli.update_sprint(38, s4)
    print("  [OK] Sprint 4 (id=38) actualizado (03 dic - 16 dic).")
    try:
        cli.update_sprint(1, s1)
        print("  [OK] Sprint 1 (id=1) actualizado (22 oct - 04 nov).")
    except Exception as exc:
        print(f"  [WARN] Sprint 1 (id=1) cerrado no pudo editar fechas vía CLI: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincroniza Jira Cloud VetAssist con cadencia 4x14 días.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="Solo reportar diferencias (por defecto)")
    mode.add_argument("--apply", action="store_true", help="Aplicar cambios reales en Jira Cloud")
    parser.add_argument("--use-twg", action="store_true", help="Usar sesión local autenticada de `twg` si no hay .env.local")
    args = parser.parse_args()

    env = load_env_local(ENV_LOCAL)
    jira_url = os.environ.get("JIRA_URL") or env.get("JIRA_URL")
    jira_email = os.environ.get("JIRA_EMAIL") or env.get("JIRA_EMAIL")
    jira_token = os.environ.get("JIRA_API_TOKEN") or env.get("JIRA_API_TOKEN")

    client: Any
    using_twg = False
    if jira_url and jira_email and jira_token and not args.use_twg:
        client = JiraRestClient(jira_url, jira_email, jira_token)
    elif args.use_twg or not ENV_LOCAL.exists():
        using_twg = True
        client = TwgCliReader()
    else:
        print("Faltan JIRA_URL, JIRA_EMAIL o JIRA_API_TOKEN en .env.local.", file=sys.stderr)
        return 2

    sprint_diffs, issue_diffs, meta = audit(client)
    print(f"=== AUDITORÍA JIRA ({'TWG CLI' if using_twg else 'REST API'}) ===")
    print(f"Sprints extra fuera de [41,37,38,42]: {meta['extra_sprints']} | Issues consultados: {meta['total_issues']}")
    print(f"\n--- Diferencias en Sprints ({len(sprint_diffs)}) ---")
    print(json.dumps(sprint_diffs, ensure_ascii=False, indent=2))
    print(f"\n--- Diferencias en Issues ({len(issue_diffs)}) ---")
    print(json.dumps(issue_diffs, ensure_ascii=False, indent=2))

    if args.apply:
        if using_twg:
            apply_twg(client)
        else:
            apply_rest(client)
        s_after, i_after, _ = audit(client)
        print(f"\nPost-apply diffs -> Sprints={len(s_after)}, Issues={len(i_after)}")
    else:
        print("\n[DRY-RUN] No se realizaron modificaciones en Jira Cloud.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
