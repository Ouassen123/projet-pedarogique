#!/usr/bin/env python3

from __future__ import annotations

import argparse
import base64
import hashlib
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
ODoo_NS = "http://www.odoo.com"


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "")).strip()


def norm(value: str) -> str:
    value = clean_text(value).lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.replace("’", "'")
    value = value.replace("-", " ")
    value = value.replace("_", " ")
    value = value.replace("\xa0", " ")
    return " ".join(value.split())


def has_arabic(value: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" for ch in value or "")


def is_valid_specialty(value: str) -> bool:
    value_n = norm(value)
    if not value_n:
        return False
    invalid_markers = [
        "faculte",
        "ecole",
        "universite",
        "institution",
        "departement",
        "department",
        "الشعبة",
        "المؤسسة",
        "جامعة",
        "كلية",
    ]
    return not any(marker in value_n for marker in invalid_markers)


STOPWORDS = {
    "de",
    "des",
    "du",
    "et",
    "a",
    "à",
    "au",
    "aux",
    "la",
    "le",
    "les",
    "d",
    "en",
    "pour",
    "l",
    "un",
    "une",
    "el",
    "e",
    "business",
}


def acronym_from_title(title: str) -> str:
    explicit = re.search(r"\(([^()]{2,20})\)", title or "")
    if explicit:
        code = re.sub(r"[^A-Za-z0-9]", "", explicit.group(1)).upper()
        if code:
            return code

    text = unicodedata.normalize("NFKD", title or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    words = re.findall(r"[A-Za-z0-9]+", text)
    letters = []
    for word in words:
        if word.lower() in STOPWORDS:
            continue
        if word.isdigit():
            continue
        letters.append(word[0].upper())
    code = "".join(letters)
    return code or "MASTER"


def unique_code_for_title(title: str, used: set[str]) -> str:
    if has_arabic(title):
        base = None
    else:
        base = acronym_from_title(title)
    if not base:
        base = "AR"
    candidate = base
    index = 2
    while candidate in used:
        candidate = f"{base}{index}"
        index += 1
    used.add(candidate)
    return candidate


def read_doc_lines(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    lines: list[str] = []
    for paragraph in root.findall(".//w:p", NS):
        txt = "".join((node.text or "") for node in paragraph.findall(".//w:t", NS))
        txt = clean_text(txt)
        if txt:
            lines.append(txt)
    return lines


def find_marker_value(lines: list[str], markers: list[str], start: int = 0) -> str:
    normalized_lines = [norm(line) for line in lines]
    for marker in markers:
        m = norm(marker)
        for idx in range(start, len(lines)):
            if m in normalized_lines[idx]:
                current = lines[idx]
                if ":" in current:
                    tail = clean_text(current.split(":", 1)[1])
                    if tail:
                        return tail
                for j in range(idx + 1, len(lines)):
                    if clean_text(lines[j]):
                        return clean_text(lines[j])
    return ""


def find_marker_index(lines: list[str], markers: list[str], start: int = 0) -> int:
    normalized_lines = [norm(line) for line in lines]
    for marker in markers:
        m = norm(marker)
        for idx in range(start, len(lines)):
            if m in normalized_lines[idx]:
                return idx
    return -1


def first_int_after(lines: list[str], start: int, limit: int | None = None) -> tuple[int, int]:
    end = len(lines) if limit is None else min(len(lines), limit)
    for idx in range(start, end):
        value = clean_text(lines[idx])
        if re.fullmatch(r"\d+", value):
            return int(value), idx
    return 0, -1


def code_semestre(code: str) -> str:
    m = re.match(r"M(\d)(\d)(\d)", code or "")
    if not m:
        return "S1"
    sem = m.group(2)
    if sem not in {"1", "2", "3", "4"}:
        sem = "1"
    return f"S{sem}"


def extract_summary_codes(lines: list[str]) -> list[tuple[str, str, int]]:
    seen: set[str] = set()
    ordered: list[tuple[str, str, int]] = []
    for idx, line in enumerate(lines):
        if re.fullmatch(r"M\d{3}", clean_text(line)) and line not in seen:
            seen.add(line)
            title = lines[idx + 1] if idx + 1 < len(lines) else ""
            ordered.append((line, clean_text(title), idx))
    return ordered


def extract_occurrences(lines: list[str]) -> dict[str, list[int]]:
    occurrences: dict[str, list[int]] = defaultdict(list)
    for idx, line in enumerate(lines):
        if re.fullmatch(r"M\d{3}", clean_text(line)):
            occurrences[clean_text(line)].append(idx)
    return occurrences


def parse_filiere_header(lines: list[str]) -> dict[str, str]:
    primary = find_marker_value(
        lines,
        [
            "Intitulé de la filière en langue principale d’enseignement",
            "عنوان المسلك باللغة الأساسية للتدريس",
        ],
    )
    title_ar = find_marker_value(
        lines,
        [
            "Traduction de l’intitulé de la filière",
            "Traduction de l'intitulé de la filière",
            "باللغة العربية",
        ],
    )
    title_fr = find_marker_value(
        lines,
        [
            "en français",
            "باللغة الفرنسية",
        ],
    )
    title_en = find_marker_value(
        lines,
        [
            "en anglais",
            "باللغة الإنجليزية",
        ],
    )
    institution = find_marker_value(
        lines,
        [
            "Établissement dont relève la filière",
            "المؤسسة التي ينتمي لها المسلك",
        ],
    )
    language = "ARABE" if has_arabic(primary or title_ar) else "FRANCAIS"
    return {
        "primary": primary,
        "ar": title_ar,
        "fr": title_fr,
        "en": title_en,
        "institution": institution,
        "language": language,
    }


def parse_filiere_responsable(lines: list[str]) -> dict[str, str]:
    if any("المنسق البيداغوجي للمسلك" in line for line in lines):
        name = find_marker_value(lines, ["الاسم والنسب"])
        grade = find_marker_value(lines, ["الإطار"])
        institution = find_marker_value(lines, ["المؤسسة"])
        department = find_marker_value(lines, ["الشعبة"])
        specialty = find_marker_value(lines, ["التخصص"])
        phone = find_marker_value(lines, ["الهاتف"])
        email = find_marker_value(lines, ["البريد الإلكتروني"])
    else:
        name = find_marker_value(lines, ["Nom et prénom", "Nom et Prénom"])
        if name.startswith("-"):
            name = clean_text(name[1:])
        grade = find_marker_value(lines, ["Grade"])
        institution = find_marker_value(lines, ["Etablissement", "Établissement"])
        department = find_marker_value(lines, ["Département"])
        specialty = find_marker_value(lines, ["Spécialité"])
        phone = find_marker_value(lines, ["Téléphone"])
        email = find_marker_value(lines, ["E-Mail", "Email"])
    return {
        "name": clean_text(name),
        "grade": clean_text(grade),
        "institution": clean_text(institution),
        "department": clean_text(department),
        "specialty": clean_text(specialty),
        "phone": clean_text(phone),
        "email": clean_text(email),
    }


def map_nature(value: str) -> str:
    value_n = norm(value)
    if not value_n:
        return "Disciplinaire"
    if "لغات" in value or "langues" in value_n:
        return "Langues"
    if "افقية" in value_n or "أفقية" in value or "horizont" in value_n or "soft" in value_n or "powerskills" in value_n:
        return "Powerskills"
    if "discipl" in value_n or "وحدات معرفية" in value_n:
        return "Disciplinaire"
    return value.strip()


def parse_module_french(block: list[str], summary_title: str, code: str) -> dict[str, object]:
    title = summary_title or find_marker_value(block, ["Intitulé du module"])
    department = find_marker_value(block, ["Département d’attache du module", "Département d'attache du module"])
    coordinator_name = find_marker_value(block, ["Nom et Prénom du Coordonnateur", "Nom et prénom du Coordonnateur"])
    if coordinator_name.startswith("-"):
        coordinator_name = clean_text(coordinator_name[1:])
    nature = find_marker_value(block, ["Nature du module"])
    credits_value = find_marker_value(block, ["Nombre de crédits"])
    vh_global_value = find_marker_value(block, ["Volume horaire du module"])
    vh_cours = vh_td = vh_tp = vh_eval = 0
    vh_table_idx = find_marker_index(block, ["VOLUME HORAIRE"])
    if vh_table_idx >= 0:
        numbers: list[int] = []
        for item in block[vh_table_idx + 1 : vh_table_idx + 8]:
            if re.fullmatch(r"\d+(?:\.\d+)?", clean_text(item)):
                numbers.append(int(float(clean_text(item).replace(",", "."))))
        if len(numbers) >= 5:
            vh_cours, vh_td, vh_tp, _, vh_eval = numbers[:5]
    return {
        "title": clean_text(title),
        "title_ar": clean_text(title) if has_arabic(title) else "",
        "nature": map_nature(nature),
        "department": clean_text(department),
        "coordinator_name": clean_text(coordinator_name),
        "semester": code_semestre(code),
        "credits": int(float(credits_value.replace(",", "."))) if credits_value else 0,
        "vh_global": int(float(vh_global_value.replace(",", "."))) if vh_global_value else 0,
        "vh_cours": vh_cours,
        "vh_td": vh_td,
        "vh_tp": vh_tp,
        "vh_evaluation": vh_eval,
    }


def parse_module_arabic(block: list[str], summary_title: str, code: str) -> dict[str, object]:
    title = summary_title or (block[2] if len(block) > 2 else "")
    numbers: list[int] = []
    idx_after_title = 3
    while idx_after_title < len(block) and len(numbers) < 2:
        if re.fullmatch(r"\d+(?:\.\d+)?", clean_text(block[idx_after_title])):
            numbers.append(int(float(clean_text(block[idx_after_title]).replace(",", "."))))
        idx_after_title += 1
    vh_global = numbers[0] if numbers else 0
    credits = numbers[1] if len(numbers) > 1 else 0
    text_after = [clean_text(item) for item in block[idx_after_title:] if clean_text(item)]
    department = text_after[0] if len(text_after) > 0 else ""
    institution = text_after[1] if len(text_after) > 1 else ""
    coordinator_name = text_after[2] if len(text_after) > 2 else ""
    grade = text_after[3] if len(text_after) > 3 else ""
    specialty = text_after[4] if len(text_after) > 4 else ""
    return {
        "title": clean_text(title),
        "title_ar": clean_text(title),
        "nature": map_nature(block[1] if len(block) > 1 else ""),
        "department": clean_text(department),
        "institution": clean_text(institution),
        "coordinator_name": clean_text(coordinator_name),
        "grade": clean_text(grade),
        "specialty": clean_text(specialty),
        "semester": code_semestre(code),
        "credits": credits,
        "vh_global": vh_global,
        "vh_cours": 0,
        "vh_td": 0,
        "vh_tp": 0,
        "vh_evaluation": 0,
    }


def split_name(full_name: str) -> dict[str, str]:
    full_name = clean_text(full_name)
    if not full_name:
        return {"nom": "", "prenom": ""}
    return {"nom": full_name, "prenom": ""}


def hash_id(prefix: str, value: str) -> str:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:10]
    safe_prefix = re.sub(r"[^a-z0-9_]+", "_", prefix.lower())
    return f"{safe_prefix}_{digest}"


def xml_field(parent: ET.Element, name: str, value: str | int | None = None, ref: str | None = None, eval_expr: str | None = None) -> None:
    field = ET.SubElement(parent, "field", {"name": name})
    if ref is not None:
        field.set("ref", ref)
    elif eval_expr is not None:
        field.set("eval", eval_expr)
    elif value is not None:
        field.text = str(value)


def add_record(root: ET.Element, xml_id: str, model: str, fields: dict[str, object]) -> ET.Element:
    rec = ET.SubElement(root, "record", {"id": xml_id, "model": model})
    for key, value in fields.items():
        if isinstance(value, dict) and value.get("ref"):
            xml_field(rec, key, ref=value["ref"])
        elif isinstance(value, dict) and value.get("eval"):
            xml_field(rec, key, eval_expr=value["eval"])
        elif value is None or value == "":
            continue
        else:
            xml_field(rec, key, value=value)
    return rec


def make_ref(xml_id: str) -> dict[str, str]:
    return {"ref": xml_id}


def make_eval(expr: str) -> dict[str, str]:
    return {"eval": expr}


def build_accreditation_descriptive(filiere: dict[str, object], module_items: list[dict[str, object]]) -> str:
    title = clean_text(filiere.get("title_fr", "")) or clean_text(filiere.get("title_ar", "")) or clean_text(filiere.get("code", ""))
    responsable = filiere.get("responsable", {}) if isinstance(filiere.get("responsable", {}), dict) else {}
    total_credits = sum(int(module.get("credits", 0) or 0) for module in module_items)
    total_vh = sum(int(module.get("vh_global", 0) or 0) for module in module_items)
    module_count = len(module_items)

    return (
        f"OBJECTIFS:\n"
        f"Assurer l'accréditation et le suivi pédagogique de la filière {title}.\n\n"
        f"INFORMATIONS GÉNÉRALES:\n"
        f"- Code filière: {clean_text(filiere.get('code', ''))}\n"
        f"- Année universitaire: 2025/2026\n"
        f"- Établissement: {clean_text(filiere.get('institution', ''))}\n"
        f"- Département: {clean_text(responsable.get('department', '')) if isinstance(responsable, dict) else ''}\n"
        f"- Coordonnateur: {clean_text(responsable.get('name', '')) if isinstance(responsable, dict) else ''}\n"
        f"- Langue principale: {clean_text(filiere.get('language', ''))}\n\n"
        f"SYNTHÈSE PÉDAGOGIQUE:\n"
        f"- Nombre de modules: {module_count}\n"
        f"- Total crédits: {total_credits}\n"
        f"- Volume horaire global: {total_vh}\n\n"
        f"COMPÉTENCES:\n"
        f"- Structurer une offre de formation cohérente et lisible.\n"
        f"- Garantir l'articulation entre modules, compétences et débouchés.\n\n"
        f"DÉBOUCHÉS:\n"
        f"- Métiers et fonctions liés à la filière {title}."
    )


def pdf_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def parse_docs(docs_root: Path) -> tuple[list[dict[str, object]], dict[str, dict[str, str]], dict[str, dict[str, object]]]:
    files = sorted([p for p in docs_root.glob("*.docx") if p.is_file()])
    filieres: list[dict[str, object]] = []
    teachers: dict[str, dict[str, str]] = {}
    modules_by_filiere: dict[str, dict[str, object]] = {}
    used_codes: set[str] = set()
    arabic_index = 1

    for path in files:
        stem = path.stem
        if "Intelligence Artificielle pour l'Economie Numérique et la Gestion" in stem or "Intelligence Artificielle pour l’Economie Numérique et la Gestion" in stem:
            continue

        lines = read_doc_lines(path)
        header = parse_filiere_header(lines)
        responsable = parse_filiere_responsable(lines)

        primary_title = clean_text(header["primary"])
        title_fr = clean_text(header["fr"])
        title_ar = clean_text(header["ar"])
        title_for_code = primary_title or title_fr or title_ar or stem
        if has_arabic(title_for_code):
            code_filiere = f"AR{arabic_index:02d}"
            arabic_index += 1
        else:
            code_filiere = unique_code_for_title(title_for_code, used_codes)

        if not title_fr and not has_arabic(title_for_code):
            title_fr = title_for_code
        if not title_ar and has_arabic(title_for_code):
            title_ar = title_for_code
        if not title_fr and title_ar:
            title_fr = title_ar
        if not title_ar and title_fr:
            title_ar = title_fr if has_arabic(title_fr) else ""

        filiere_record = {
            "path": path,
            "title_fr": title_fr,
            "title_ar": title_ar,
            "code": code_filiere,
            "language": header["language"],
            "institution": header["institution"],
            "responsable": responsable,
        }
        filieres.append(filiere_record)

        responsable_key = f"{responsable['name']}|{responsable['grade']}|{responsable['institution']}|{responsable['department']}|{responsable['specialty']}"
        teachers.setdefault(responsable_key, responsable)

        occurrences = extract_occurrences(lines)
        summary_codes = extract_summary_codes(lines)
        module_items: list[dict[str, object]] = []
        for code, summary_title, _summary_idx in summary_codes:
            positions = occurrences.get(code, [])
            if not positions:
                continue
            detail_idx = positions[1] if len(positions) > 1 else positions[0]
            next_positions = [occurrences[c][1] if len(occurrences[c]) > 1 else occurrences[c][0] for c, _, _ in summary_codes if occurrences.get(c)]
            next_positions = [pos for pos in next_positions if pos > detail_idx]
            next_start = min(next_positions) if next_positions else len(lines)
            block = lines[detail_idx:next_start]
            if len(block) < 3:
                continue
            if norm(block[1]) in {"intitule du module", "intitule du module"}:
                parsed = parse_module_french(block, summary_title, code)
            else:
                parsed = parse_module_arabic(block, summary_title, code)
            parsed["code"] = code
            module_items.append(parsed)

            module_coord = clean_text(parsed.get("coordinator_name", ""))
            if module_coord:
                teacher_key = f"{module_coord}|{parsed.get('grade','')}|{parsed.get('institution','')}|{parsed.get('department','')}|{parsed.get('specialty','')}"
                teachers.setdefault(
                    teacher_key,
                    {
                        "name": module_coord,
                        "grade": clean_text(parsed.get("grade", "")),
                        "institution": clean_text(parsed.get("institution", header["institution"])),
                        "department": clean_text(parsed.get("department", "")),
                        "specialty": clean_text(parsed.get("specialty", "")),
                        "phone": "",
                        "email": "",
                    },
                )

        modules_by_filiere[code_filiere] = {
            "items": module_items,
            "title_fr": title_fr,
            "title_ar": title_ar,
        }

    return filieres, teachers, modules_by_filiere


def build_xml(filieres: list[dict[str, object]], teachers: dict[str, dict[str, str]], modules_by_filiere: dict[str, dict[str, object]]) -> ET.Element:
    root = ET.Element("odoo")
    filiere_by_code = {clean_text(filiere["code"]): filiere for filiere in filieres}
    document_codes: set[str] = set()
    missing_pdf_codes: list[str] = []

    grade_values = sorted({clean_text(t.get("grade", "")) for t in teachers.values() if clean_text(t.get("grade", ""))})
    specialty_values = sorted({clean_text(t.get("specialty", "")) for t in teachers.values() if is_valid_specialty(clean_text(t.get("specialty", "")))})
    department_values = sorted({clean_text(t.get("department", "")) for t in teachers.values() if clean_text(t.get("department", ""))})
    nature_values = ["Disciplinaire", "Langues", "Powerskills"]

    for grade in grade_values:
        add_record(root, f"docx_grade_{hash_id('grade', grade)}", "master.grade", {"grade": grade})

    for specialty in specialty_values:
        add_record(root, f"docx_specialite_{hash_id('specialite', specialty)}", "master.specialite", {"specialite": specialty})

    for department in department_values:
        add_record(root, f"docx_departement_{hash_id('departement', department)}", "master.departement", {"nom": department})

    for nature in nature_values:
        add_record(root, f"docx_nature_{hash_id('nature', nature)}", "master.nature", {"nature": nature})

    for semestre in ["S1", "S2", "S3", "S4"]:
        add_record(root, f"docx_semestre_{semestre.lower()}", "master.semestre", {"code_semestre": semestre})

    teacher_xmlids: dict[str, str] = {}
    for key, teacher in sorted(teachers.items(), key=lambda item: item[1].get("name", "")):
        xml_id = f"docx_teacher_{hash_id('teacher', key)}"
        teacher_xmlids[key] = xml_id
        values: dict[str, object] = {"nom": teacher.get("name", "")}
        if teacher.get("prenom"):
            values["prenom"] = teacher["prenom"]
        if teacher.get("institution"):
            values["etablissement_attache"] = teacher["institution"]
        if teacher.get("phone"):
            values["telephone"] = teacher["phone"]
        if teacher.get("email"):
            values["email"] = teacher["email"]
        if teacher.get("grade"):
            grade_name = clean_text(teacher["grade"])
            values["grade_id"] = make_ref(f"docx_grade_{hash_id('grade', grade_name)}")
        if is_valid_specialty(clean_text(teacher.get("specialty", ""))):
            specialty_name = clean_text(teacher["specialty"])
            values["specialite_id"] = make_ref(f"docx_specialite_{hash_id('specialite', specialty_name)}")
        if teacher.get("department"):
            department_name = clean_text(teacher["department"])
            values["departement_id"] = make_ref(f"docx_departement_{hash_id('departement', department_name)}")
        add_record(root, xml_id, "master.enseignant", values)

    filiere_xmlids: dict[str, str] = {}
    for filiere in filieres:
        code = filiere["code"]
        xml_id = f"docx_filiere_{code.lower()}"
        filiere_xmlids[code] = xml_id
        responsable = filiere["responsable"]
        resp_key = f"{responsable['name']}|{responsable['grade']}|{responsable['institution']}|{responsable['department']}|{responsable['specialty']}"
        values = {
            "code_filiere": code,
            "cycle": "master",
            "nom_filiere_fr": filiere["title_fr"] or filiere["title_ar"],
            "nom_filiere_ar": filiere["title_ar"] or filiere["title_fr"],
            "langue_principale": filiere["language"],
            "state": "brouillon",
        }
        if responsable.get("department"):
            values["departement_id"] = make_ref(f"docx_departement_{hash_id('departement', responsable['department'])}")
        if resp_key in teacher_xmlids:
            values["responsable_id"] = make_ref(teacher_xmlids[resp_key])
        values["state"] = "accreditee"
        add_record(root, xml_id, "master.filiere", values)

    accreditation_xmlids: dict[str, str] = {}
    for filiere in filieres:
        code = filiere["code"]
        data = modules_by_filiere.get(code, {})
        module_items = data.get("items", [])
        xml_id = f"docx_accreditation_{code.lower()}"
        accreditation_xmlids[code] = xml_id
        title = clean_text(filiere.get("title_fr", "")) or clean_text(filiere.get("title_ar", "")) or code
        values = {
            "nom": f"Accréditation {title} 2025-2026",
            "filiere_id": make_ref(filiere_xmlids[code]),
            "annee_id": make_ref("annee_universitaire_2025_2026"),
            "descriptive": build_accreditation_descriptive(filiere, module_items),
            "state": "accreditee",
        }
        add_record(root, xml_id, "master.accreditation", values)

    pdf_sources = [
        ("EDDI", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ Économie de Développement Durable et d'Innovation .pdf")),
        ("FFC", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ FINANCE FISCALITE & COMPTABILITE(1).pdf")),
        ("LPTI", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ Logistique Portuaire et Transport International (LPTI).pdf")),
        ("MRHQ", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ Management des ressources humaines et de la qualité (1).pdf")),
        ("AR01", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ الدراسات العقارية والتوثيق الرقمي.pdf")),
        ("AR02", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ السياسة الجنائية و رصد وتحليل الظاهرة الاجرامية.pdf")),
        ("AR04", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ القانون المدني والأعمال والمعاملات الائتمانية(1).pdf")),
        ("AR05", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ القانون المقارن للأعمال.pdf")),
        ("AR06", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ القانون والعلوم الإدارية والمالية للتنمية(1).pdf")),
        ("AR09", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ المنازعات المدنية و التجارية .pdf")),
        ("AR10", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ المهن القانونية و القضائية و التحولات الاقتصادية و الرقمية.pdf")),
        ("AR11", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ النظام الجمركي ومنازعات الاستثمار.pdf")),
        ("AR12", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ حقوق الإنسان والتفاضي الدولي(1).pdf")),
        ("AR13", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ قانون المنازعات.pdf")),
        ("AR14", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ Droit Administratif,  constitutionnel  , gouvernance territoriale et développement durable     (1).pdf")),
        ("DA", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ DROIT DES AFFAIRES ET E.BUSINESS.pdf")),
        ("DIP", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ Droit international public .pdf")),
        ("DPACI", Path(r"C:\Users\viet\Desktop\rida 1-06-26\pdf\Descriptif Filière_ droit public des affaire et de commerce international .pdf")),
    ]

    for code, pdf_path in pdf_sources:
        accreditation_xmlid = accreditation_xmlids.get(code)
        filiere = filiere_by_code.get(code, {})
        if not accreditation_xmlid:
            continue
        if not pdf_path.exists():
            missing_pdf_codes.append(code)
            continue
        add_record(
            root,
            f"docx_document_{code.lower()}",
            "master.document.accreditation",
            {
                "nom_document": f"Descriptif Filière - {clean_text(filiere.get('title_fr', '')) or clean_text(filiere.get('title_ar', '')) or code}",
                "type_document": "accreditation",
                "accreditation_id": make_ref(accreditation_xmlid),
                "annee_id": make_ref("annee_universitaire_2025_2026"),
                "fichier_nom": pdf_path.name,
                "fichier": pdf_b64(pdf_path),
            },
        )
        document_codes.add(code)

    build_xml.document_codes = document_codes  # type: ignore[attr-defined]
    build_xml.missing_pdf_codes = missing_pdf_codes  # type: ignore[attr-defined]

    nature_xmlids = {
        "Disciplinaire": f"docx_nature_{hash_id('nature', 'Disciplinaire')}",
        "Langues": f"docx_nature_{hash_id('nature', 'Langues')}",
        "Powerskills": f"docx_nature_{hash_id('nature', 'Powerskills')}",
    }

    for code, data in modules_by_filiere.items():
        filiere_xmlid = filiere_xmlids.get(code)
        for module in data["items"]:
            mod_code = module.get("code", "")
            xml_id = f"docx_module_{code.lower()}_{mod_code.lower()}"
            values: dict[str, object] = {
                "code_module": mod_code,
                "nom_module": module.get("title", ""),
                "credits": module.get("credits", 0),
                "vh_cours": module.get("vh_cours", 0),
                "vh_td": module.get("vh_td", 0),
                "vh_tp": module.get("vh_tp", 0),
                "vh_evaluation": module.get("vh_evaluation", 0),
                "vh_global": module.get("vh_global", 0),
                "semestre_id": make_ref(f"docx_semestre_{str(module.get('semester', 'S1')).lower()}") if str(module.get("semester", "S1")).startswith("S") else make_ref("docx_semestre_s1"),
            }
            title_ar = clean_text(module.get("title_ar", ""))
            if title_ar and title_ar != clean_text(module.get("title", "")):
                values["nom_module_ar"] = title_ar
            if filiere_xmlid:
                values["filiere_id"] = make_ref(filiere_xmlid)
            accreditation_xmlid = accreditation_xmlids.get(code)
            if accreditation_xmlid:
                values["accreditation_id"] = make_ref(accreditation_xmlid)
            nature = clean_text(module.get("nature", ""))
            if nature in nature_xmlids:
                values["nature_ids"] = make_eval(f"[(6, 0, [ref('{nature_xmlids[nature]}')])]" )
            coord = clean_text(module.get("coordinator_name", ""))
            if coord:
                teacher_key = None
                for key, teacher in teachers.items():
                    if clean_text(teacher.get("name", "")) == coord and clean_text(teacher.get("grade", "")) == clean_text(module.get("grade", "")):
                        teacher_key = key
                        break
                if teacher_key and teacher_key in teacher_xmlids:
                    values["responsable_id"] = make_ref(teacher_xmlids[teacher_key])
            add_record(root, xml_id, "master.module", values)

    return root


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--docs-root",
        default=r"C:\Users\viet\Desktop\rida 1-06-26\مسالك الماستر المحينة 2025-2026",
    )
    parser.add_argument(
        "--output",
        default=r"c:\Users\viet\Desktop\projet pedarogique\addons\gestion_des_masters\data\formation_master_docx.xml",
    )
    args = parser.parse_args()

    docs_root = Path(args.docs_root)
    output = Path(args.output)
    filieres, teachers, modules_by_filiere = parse_docs(docs_root)
    root = build_xml(filieres, teachers, modules_by_filiere)
    ET.indent(root, space="    ")
    tree = ET.ElementTree(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(output, encoding="utf-8", xml_declaration=True)
    print(f"[OK] Filieres: {len(filieres)}")
    print(f"[OK] Enseignants: {len(teachers)}")
    print(f"[OK] Fichier XML: {output}")
    for filiere in filieres:
        code = filiere["code"]
        count = len(modules_by_filiere.get(code, {}).get("items", []))
        print(f" - {code}: {count} modules")
    document_codes = getattr(build_xml, "document_codes", set())
    missing_pdf_codes = getattr(build_xml, "missing_pdf_codes", [])
    print(f"[OK] Documents PDF liés: {len(document_codes)}")
    if missing_pdf_codes:
        print(f"[WARN] PDF manquant pour: {', '.join(missing_pdf_codes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
