"""Enkel RAG: finner relevante rutiner og lar en lokal modell (Ollama) svare."""
import math, pathlib, re
import ollama

MODELL = "llama3.2"          # chat-modell i Ollama (prøv gjerne "gemma2:9b" for bedre norsk)
EMBED = "nomic-embed-text"   # embedding-modell i Ollama
TERSKEL = 0.60               # standard: hvor lik en rutine må være spørsmålet (kan justeres i appen)
KUNNSKAP = pathlib.Path(__file__).parent / "kunnskap"

INGEN_RUTINE = ("Jeg finner ingen rutine for dette. "
                "Meld fra til IT, så hjelper de deg.")

# Småord som ikke skal telle i ordsøket ("lager" betyr både varelager og å lage noe)
STOPPORD = set("""hvordan hva hvem hvor hvorfor når jeg du vi de den det en et er har kan ikke
ikkje seg til på i og med for av om som må skal vil min mitt mine meg deg lager lage gjør gjøre
fikk får få noe noen rar veldig bare så hei hallo""".split())

HILSEN = ("hei", "hallo", "heisann", "god morgen", "hvem er du", "hva kan du", "hjelp")
_HILSEN_RE = r"(?:" + "|".join(HILSEN) + r")\b[\s,.!?:;–-]*"

SYSTEM = (
    "Du er en IT-assistent for lageransatte i Norge. Regler:\n"
    "1. Svar BARE med informasjon fra RUTINER. Ikke legg til egne tips.\n"
    "2. Skriv korrekt norsk bokmål, kort og enkelt.\n"
    "3. Svar med nummererte steg, uten innledning som 'Her er svar'.\n"
    "4. Hvis rutinene ikke dekker spørsmålet, svar nøyaktig: " + INGEN_RUTINE
)

def last_biter():
    """Deler hver .md-fil i biter, én bit per overskrift (#)."""
    biter = []
    for fil in sorted(KUNNSKAP.glob("*.md")):
        for del_ in re.split(r"\n(?=# )", fil.read_text(encoding="utf-8")):
            if del_.strip():
                tittel = del_.strip().splitlines()[0].lstrip("# ").strip()
                biter.append({"kilde": fil.name, "tittel": tittel, "tekst": del_.strip(),
                              "ord": ord_i(del_)})
    return biter

def ord_i(tekst):
    """Viktige ord (de 5 første bokstavene, så 'skanneren' og 'skanner' matcher)."""
    ord_ = re.findall(r"[a-zæøå0-9-]+", tekst.lower())
    return {o[:5] for o in ord_ if len(o) > 2 and o not in STOPPORD}

def uten_hilsen(tekst):
    """Fjerner hilsener først i meldingen: 'Hei, skanneren virker ikke' -> 'skanneren virker ikke'."""
    return re.sub(rf"^\s*(?:{_HILSEN_RE})+", "", tekst, flags=re.I).strip()

def er_bare_hilsen(tekst):
    """Sant hvis meldingen har en hilsen og ingen andre viktige ord."""
    rest, antall = re.subn(rf"\b{_HILSEN_RE}", " ", tekst, flags=re.I)
    return antall > 0 and not ord_i(rest) - {"hjelp"}

def embed(tekst, type_="search_document"):
    # nomic-embed-text gir bedre treff med merkelapp foran teksten
    return ollama.embeddings(model=EMBED, prompt=f"{type_}: {tekst}")["embedding"]

def likhet(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

class Assistent:
    def __init__(self):
        self.biter = last_biter()
        for b in self.biter:
            b["vektor"] = embed(b["tekst"], "search_document")

    def finn(self, sporsmal, antall=2):
        v = embed(sporsmal, "search_query")
        scoret = sorted(((likhet(v, b["vektor"]), b) for b in self.biter),
                        key=lambda x: x[0], reverse=True)[:antall]
        return scoret

    def presentasjon(self):
        emner = "\n".join(f"- {b['tittel']}" for b in self.biter)
        return ("Hei! Jeg er lagerets IT-assistent. Jeg hjelper deg med vanlige IT-problemer "
                "ved å vise riktig rutine, steg for steg. Jeg kan hjelpe med:\n\n" + emner +
                "\n\nBeskriv problemet ditt, for eksempel «Skanneren kobler seg ikke til».")

    def svar(self, sporsmal, bruk_ai=False, terskel=TERSKEL):
        if er_bare_hilsen(sporsmal):
            return self.presentasjon(), [], []
        sporsmal = uten_hilsen(sporsmal)
        scoret = self.finn(sporsmal, antall=4)
        sp_ord = ord_i(sporsmal)
        # Hybrid-søk: høy AI-likhet OG minst ett viktig ord felles med rutinen
        treff = [b for s, b in scoret if s >= terskel and sp_ord & b["ord"]]
        poeng = [round(s, 2) for s, _ in scoret[:2]]
        # Ingen relevant rutine: ikke spør modellen i det hele tatt -> ingen oppdiktede svar
        if not treff:
            return INGEN_RUTINE, [], poeng
        # Standard: vis den offisielle rutinen ordrett (AI brukes bare til å finne den)
        if not bruk_ai:
            beste = treff[0]
            tekst = beste["tekst"].split("\n", 1)[1].strip() if "\n" in beste["tekst"] else beste["tekst"]
            return tekst, [f"{beste['tittel']} ({beste['kilde']})"], poeng
        kontekst = "\n\n".join(b["tekst"] for b in treff)
        svar = ollama.chat(
            model=MODELL,
            messages=[{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": f"RUTINER:\n{kontekst}\n\nSPØRSMÅL: {sporsmal}"}],
            options={"temperature": 0},
        )
        kilder = list(dict.fromkeys(f"{b['tittel']} ({b['kilde']})" for b in treff))
        return svar["message"]["content"].strip(), kilder, poeng
