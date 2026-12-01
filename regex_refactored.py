"""Refaktoryzowana wersja regex_test.py (adnotacje odwołań prawnych dla Label Studio).

Zachowanie zewnętrzne (pliki JSON, CSV, komunikaty) jest identyczne z wersją pierwotną.
Wzorce regex (sekcja PATTERNS) zostały przeniesione bez zmian.
"""
import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Protocol

metadata_regex_file = Path("data/processed/metadata_regex_refactored.csv")

# ----------------------------------------------------------------------------
# PATTERNS (bez zmian względem regex_test.py)
# ----------------------------------------------------------------------------
# Article references
ART_PATTERN = re.compile(
    r'art\.\s*'
    r'\d+(?:\.\d+)*[a-z]*'
    r'(?:\s*(?:,|i|oraz|-|–)\s*'
    r'\d+(?:\.\d+)*[a-z]*)*',
    re.IGNORECASE
)

# Paragraph references
PAR_PATTERN = re.compile(
    r'§\s*\d+[a-z]*'
    r'(?:\s*(?:,|i|oraz|-|–)\s*\d+[a-z]*)*',
    re.IGNORECASE
)

# Subsection references
UST_PATTERN = re.compile(
    r'\bust\.\s*'
    r'\d+[a-z]*'
    r'(?:\s*(?:,|i|oraz|lub|albo|-|–)\s*\d+[a-z]*)*',
    re.IGNORECASE
)

# Point references
PKT_PATTERN = re.compile(
    r'\bpkt\.?\s*\d+[a-z]*'
    r'(?:\s*(?:,|i|oraz|-|–)\s*\d+[a-z]*)*',
    re.IGNORECASE
)

# Letter references
LIT_PATTERN = re.compile(
    r'\blit\.\s*[a-z]+'
    r'(?:\s*(?:,|i|oraz|-|–)\s*[a-z]+)*',
    re.IGNORECASE
)

ORDINALS = (
    r'pierwszym|pierwszego|pierwsze|pierwszy|'
    r'drugiego|drugie|drugim|drugi|'
    r'trzeciego|trzecim|trzecie|trzeci|'
    r'czwartym|czwartego|czwarte|czwarty|'
    r'piątym|piątego|piąte|piąty|'
    r'szóstym|szóstego|szóste|szósty|'
    r'siódmym|siódmego|siódme|siódmy|'
    r'ósmym|ósmego|ósme|ósmy|'
    r'dziewiątym|dziewiątego|dziewiąte|dziewiąty|'
    r'dziesiątym|dziesiątego|dziesiąte|dziesiąty'
)

# TIRET
TIR_PATTERN = re.compile(
    rf'\btiret\s+(?:{ORDINALS})'
    rf'(?:\s*(?:,|i|oraz)\s*(?:{ORDINALS}))*',   
    re.IGNORECASE
)

# PODWÓJNY TIRET
PODW_TIR_PATTERN = re.compile(
    rf'\bpodwójne\s+tiret\s+(?:{ORDINALS})'
    rf'(?:\s*(?:,|i|oraz)\s*(?:{ORDINALS}))*',
    re.IGNORECASE
)

# ZDANIE
ZDA_PATTERN = re.compile(
    rf'\b(?:zdanie|zdania|zdaniu|zdaniem)\s+'
    rf'(?:{ORDINALS})'
    rf'(?:\s*(?:,|i|oraz)\s*(?:{ORDINALS}))*',
    re.IGNORECASE
)

# PUBLIKATORY 

# DZIENNIK USTAW 
DU_PATTERN = re.compile(
    r'\bDz\.\s*U\.'
    r'(?:\s+z\s+\d{4}\s+r\.)?'
    r'\s+poz\.\s*\d+'
    r'(?:\s*(?:,|i|oraz)\s*\d+)*'
    r'(?:'
        r'\s*(?:,|i|oraz)?\s*'
        r'z\s+\d{4}\s+r\.'
        r'\s+poz\.\s*\d+'
        r'(?:\s*(?:,|i|oraz)\s*\d+)*'
    r')*',
    re.IGNORECASE
)

# MONITOR POLSKI
MP_PATTERN = re.compile(
    r'\bM\.\s*P\.'
    r'(?:\s+z\s+\d{4}\s+r\.)?'
    r'\s+poz\.\s*\d+'
    r'(?:\s*(?:,|i|oraz)\s*\d+)*'
    r'(?:'
        r'\s*(?:,|i|oraz)?\s*'
        r'z\s+\d{4}\s+r\.'
        r'\s+poz\.\s*\d+'
        r'(?:\s*(?:,|i|oraz)\s*\d+)*'
    r')*',
    re.IGNORECASE
)

SERIES_PATTERN = r'(?:C|L|S|CI|CA|CE|LI)'

# DZIENNIK URZĘDOWY UE
DUE_PATTERN = re.compile(
    rf'\bDz\.\s*Urz\.\s*UE\s+'
    rf'{SERIES_PATTERN}\s+\d+'
    rf'\s+z\s+\d{2}\.\d{2}\.\d{4}'
    rf',\s*str\.\s*\d+',
    re.IGNORECASE
)

# DZIENNIK URZĘDOWY WE
DWE_PATTERN = re.compile(
    rf'\bDz\.\s*Urz\.\s*WE\s+'
    rf'{SERIES_PATTERN}\s+\d+'
    rf'\s+z\s+\d{2}\.\d{2}\.\d{4}'
    rf',\s*str\.\s*\d+',
    re.IGNORECASE
)

# DZIENNIK URZĘDOWY UE Polskie wydanie specjalne
DUE_PL_PATTERN = re.compile(
    r'\bDz\.\s*Urz\.\s*UE\s+'
    r'Polskie\s+wydanie\s+specjalne\b',
    re.IGNORECASE
)

# MONITOR SĄDOWY GOSPODARCZY
MSG_PATTERN = re.compile(
    r'\bM\.\s*S\.\s*G\.',
    re.IGNORECASE
)

# DZIENNIK URZĘDOWY MINISTRA
MIN_PATTERN = re.compile(
    r'\bDz\.\s*Urz\.\s*Min\.',
    re.IGNORECASE
)

#DZIENNIK URZĘDOWY URZĘDÓw CENTRALNYCH
DUC_PATTERN = re.compile(
    r'\bDz\.\s*Urz\.(?!\s*(?:UE\b|WE\b|Min\.|Woj\.))',
    re.IGNORECASE
)

WOJEWODZTWO_PATTERN = (
    r'Dol\.?|Dolnośląskiego|'
    r'Kuj\.?|Kujawsko-Pomorskiego|'
    r'Lubel\.?|Lubelskiego|'
    r'Lubus\.?|Lubuskiego|'
    r'Łódz\.?|Łódzkiego|'
    r'Mał\.?|Małopolskiego|'
    r'Maz\.?|Mazowieckiego|'
    r'Opol\.?|Opolskiego|'
    r'Podk\.?|Podkarpackiego|'
    r'Podl\.?|Podlaskiego|'
    r'Pom\.?|Pomorskiego|'
    r'Śląsk\.?|Śląskiego|'
    r'Święt\.?|Świętokrzyskiego|'
    r'War\.?|Warmińsko-Mazurskiego|'
    r'Wiel\.?|Wielkopolskiego|'
    r'Zach\.?|Zachodniopomorskiego|'
)

# WOJEWÓDZKI DZIENNIK URZĘDOWY
WDU_PATTERN = re.compile(
    rf'\bDz\.\s*Urz\.\s*Woj\.\s+(?:{WOJEWODZTWO_PATTERN})',
    re.IGNORECASE
)


# ----------------------------------------------------------------------------
# Wspólny element: tworzenie adnotacji w formacie Label Studio
# ----------------------------------------------------------------------------
def add_entity(entities, start, end, text, label):
    """Append one Label Studio-compatible entity annotation."""
    entities.append(
        {
            "from_name": "label",
            "to_name": "text",
            "type": "labels",
            "value": {
                "start": start,
                "end": end,
                "text": text,
                "labels": [label]
            }
        }
    )


# ----------------------------------------------------------------------------
# 3.1 OCP: odwołania (art., §, ust., ...) opisane danymi, nie kopiowanym kodem
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class ReferenceSpec:
    """Opis jednej rodziny odwołań: etykieta + wzorce całości, klucza i wartości."""
    label: str
    pattern: re.Pattern
    key_pattern: re.Pattern
    value_pattern: re.Pattern


def _rx(expr, flags=re.IGNORECASE):
    return re.compile(expr, flags)


# Kolejność ma znaczenie (stabilne sortowanie wyników): taka jak w wersji pierwotnej.
REFERENCE_SPECS = (
    ReferenceSpec("ART", ART_PATTERN, _rx(r'\bart\.'), _rx(r'\d+(?:\.\d+)*[a-z]*')),
    ReferenceSpec("PAR", PAR_PATTERN, _rx(r'§'), _rx(r'\d+[a-z]*')),
    ReferenceSpec("UST", UST_PATTERN, _rx(r'\bust\.'), _rx(r'\d+[a-z]*')),
    ReferenceSpec("PKT", PKT_PATTERN, _rx(r'\bpkt\.?'), _rx(r'\d+[a-z]*')),
    ReferenceSpec("LIT", LIT_PATTERN, _rx(r'\blit\.'), _rx(r'[a-z]+')),
    ReferenceSpec("TIR", TIR_PATTERN, _rx(r'\btiret'), _rx(rf'(?:{ORDINALS})')),
    ReferenceSpec(
        "PODW_TIR", PODW_TIR_PATTERN,
        _rx(r'\bpodwójne\s+tiret'), _rx(rf'(?:{ORDINALS})'),
    ),
    ReferenceSpec(
        "ZDA", ZDA_PATTERN,
        _rx(r'\b(?:zdanie|zdania|zdaniu|zdaniem)'), _rx(rf'(?:{ORDINALS})'),
    ),
)


def process_reference(text, match, spec):
    """Create separate annotations for a reference key and its values."""
    entities = []

    reference_text = match.group()
    reference_start = match.start()

    key_match = spec.key_pattern.search(reference_text)
    if not key_match:
        return entities

    key_start = reference_start + key_match.start()
    key_end = reference_start + key_match.end()
    add_entity(entities, key_start, key_end,
               text[key_start:key_end], f"{spec.label}_KEY")

    for value_match in spec.value_pattern.finditer(reference_text, key_match.end()):
        start = reference_start + value_match.start()
        end = reference_start + value_match.end()
        add_entity(entities, start, end, text[start:end], f"{spec.label}_VAL")

    return entities


def annotate_references(text, specs=REFERENCE_SPECS):
    entities = []
    for spec in specs:
        for match in spec.pattern.finditer(text):
            entities.extend(process_reference(text, match, spec))
    return entities


# ----------------------------------------------------------------------------
# 4.1 Template Method: publikatory (Dz.U., M.P., Dz.Urz. UE, ...)
# ----------------------------------------------------------------------------
class PublicationAnnotator:
    """Szkielet adnotowania publikatora (Template Method).

    annotate_match() jest metodą szablonową: znajdź klucz -> dodaj PUB_KEY ->
    wywołaj hak annotate_values(). Podklasy zmieniają tylko wzorce i/lub hak.
    """

    def __init__(self, pattern, key_pattern=None):
        self.pattern = pattern
        self.key_pattern = key_pattern if key_pattern is not None else pattern

    def annotate(self, text):
        entities = []
        for match in self.pattern.finditer(text):
            entities.extend(self.annotate_match(text, match))
        return entities

    def annotate_match(self, text, match):
        return self.annotate_segment(text, match.group(), match.start())

    def annotate_segment(self, text, segment_text, segment_start):
        entities = []
        key_match = self.key_pattern.search(segment_text)
        if not key_match:
            return entities

        key_start = segment_start + key_match.start()
        key_end = segment_start + key_match.end()
        add_entity(entities, key_start, key_end,
                   text[key_start:key_end], "PUB_KEY")

        entities.extend(
            self.annotate_values(text, segment_text, segment_start, key_match)
        )
        return entities

    def annotate_values(self, text, segment_text, segment_start, key_match):
        """Hak: domyślnie publikator ma tylko klucz, bez wartości."""
        return []

    @staticmethod
    def _add_values(text, value_pattern, segment_text, segment_start, pos=0):
        entities = []
        for value_match in value_pattern.finditer(segment_text, pos):
            start = segment_start + value_match.start()
            end = segment_start + value_match.end()
            add_entity(entities, start, end, text[start:end], "PUB_VAL")
        return entities


class DzUMpAnnotator(PublicationAnnotator):
    """Dz.U. / M.P.: jedno dopasowanie może zawierać kilka części ('... oraz z 2020 r. poz. 5')."""

    _PREFIX = (
        r'(?:'
            r'\bDz\.\s*U\.(?:\s+z\s+\d{4}\s+r\.)?\s+poz\.'
        r'|'
            r'\bM\.\s*P\.(?:\s+z\s+\d{4}\s+r\.)?\s+poz\.'
        r'|'
            r'\bz\s+\d{4}\s+r\.\s+poz\.'
        r')'
    )
    PART_PATTERN = re.compile(
        _PREFIX + r'\s*\d+(?:\s*(?:,|i|oraz)\s*\d+)*', re.IGNORECASE
    )
    PART_KEY_PATTERN = re.compile(_PREFIX, re.IGNORECASE)
    NUMBER_PATTERN = re.compile(r'\d+')

    def __init__(self, pattern):
        super().__init__(pattern, self.PART_KEY_PATTERN)

    def annotate_match(self, text, match):
        entities = []
        publication_text = match.group()
        for part in self.PART_PATTERN.finditer(publication_text):
            entities.extend(
                self.annotate_segment(
                    text, part.group(), match.start() + part.start()
                )
            )
        return entities

    def annotate_values(self, text, segment_text, segment_start, key_match):
        return self._add_values(
            text, self.NUMBER_PATTERN, segment_text, segment_start, key_match.end()
        )


class EuPublicationAnnotator(PublicationAnnotator):
    """Dz.Urz. UE / WE: wartością jest numer po literze serii."""

    KEY_PATTERN = re.compile(
        r'\bDz\.\s*Urz\.\s*(?:UE|WE)\s+[LCA]', re.IGNORECASE
    )
    VALUE_PATTERN = re.compile(r'(?<=[LCA]\s)\d+')

    def __init__(self, pattern):
        super().__init__(pattern, self.KEY_PATTERN)

    def annotate_values(self, text, segment_text, segment_start, key_match):
        # zachowanie pierwotne: wartości szukane w całym tekście publikatora
        return self._add_values(text, self.VALUE_PATTERN, segment_text, segment_start)


PUBLICATION_ANNOTATORS = (
    DzUMpAnnotator(DU_PATTERN),
    DzUMpAnnotator(MP_PATTERN),
    EuPublicationAnnotator(DUE_PATTERN),
    EuPublicationAnnotator(DWE_PATTERN),
    PublicationAnnotator(DUE_PL_PATTERN),
    PublicationAnnotator(MSG_PATTERN),
    PublicationAnnotator(MIN_PATTERN),
    PublicationAnnotator(DUC_PATTERN, key_pattern=re.compile(r'\bDz\.\s*Urz\.', re.IGNORECASE)),
    PublicationAnnotator(WDU_PATTERN),
)


def find_references(
    text,
    publication_annotators=PUBLICATION_ANNOTATORS,
    reference_specs=REFERENCE_SPECS,
):
    """Find all supported legal references and return sorted annotations."""
    entities = []
    for annotator in publication_annotators:
        entities.extend(annotator.annotate(text))
    entities.extend(annotate_references(text, reference_specs))

    entities.sort(key=lambda x: (x["value"]["start"], x["value"]["end"]))
    return entities


# ----------------------------------------------------------------------------
# 4.2 Strategy: sposób zapisu adnotacji
# ----------------------------------------------------------------------------
class AnnotationWriter(Protocol):
    def write(self, text: str, entities: list, output_path: Path) -> None: ...


class LabelStudioJsonWriter:
    """Strategia zapisu: pre-adnotacje w formacie importu Label Studio."""

    def __init__(self, model_version="regex-1.0"):
        self.model_version = model_version

    def write(self, text, entities, output_path):
        data = {
            "data": {"text": text},
            "predictions": [
                {"model_version": self.model_version, "result": entities}
            ],
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# ----------------------------------------------------------------------------
# 3.2 SRP: każdy etap potoku w osobnej klasie / funkcji
# ----------------------------------------------------------------------------
class DocumentRepository:
    """Odpowiada wyłącznie za dostęp do plików wejściowych i ścieżek wyjściowych."""

    def __init__(self, input_dir: Path, output_dir: Path):
        self.input_dir = input_dir
        self.output_dir = output_dir

    def ensure_output_dir(self):
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def list_documents(self):
        return list(self.input_dir.glob("*.txt"))

    def read(self, file_path: Path) -> str:
        return file_path.read_text(encoding="utf-8")

    def output_path_for(self, file_path: Path) -> Path:
        return self.output_dir / f"{file_path.stem}.json"


class MetadataLog:
    """Odpowiada wyłącznie za dopisywanie wierszy do CSV z metadanymi."""

    FIELDNAMES = ["part", "file_name", "number_of_entities"]

    def __init__(self, path: Path, part):
        self.path = path
        self.part = part

    def append(self, file_name, number_of_entities):
        file_exists = self.path.exists()
        with open(self.path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            if not file_exists:
                writer.writeheader()
            writer.writerow({
                "part": self.part,
                "file_name": file_name,
                "number_of_entities": number_of_entities,
            })


def process_document(file_path, repository, annotate, writer, metadata, report=print):
    """Jeden dokument: wczytaj -> zaadnotuj -> zapisz -> zaloguj metadane."""
    report(f"\nPrzetwarzanie: {file_path.name}")

    text = repository.read(file_path)
    entities = annotate(text)

    output_path = repository.output_path_for(file_path)
    writer.write(text, entities, output_path)
    metadata.append(file_path.name, len(entities))

    report(f"  znaleziono: {len(entities)} encji")
    report(f"  zapisano: {output_path}")


def run(repository, annotate, writer, metadata, report=print):
    """Cały potok; wszystkie zależności wstrzykiwane (DIP)."""
    repository.ensure_output_dir()

    files = repository.list_documents()
    if not files:
        report("Nie znaleziono plików TXT.")
        return

    for file_path in files:
        process_document(file_path, repository, annotate, writer, metadata, report)


def main():
    """Annotate every processed TXT file and save one JSON file per document."""
    part = 10
    run(
        repository=DocumentRepository(
            Path(f"data/processed/txt/part_{part}"),
            Path(f"data/processed/json_refactored/part_{part}"),
        ),
        annotate=find_references,
        writer=LabelStudioJsonWriter(),
        metadata=MetadataLog(metadata_regex_file, part),
    )


if __name__ == "__main__":
    main()
