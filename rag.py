"""Enkel RAG: finner relevante rutiner og lar en lokal modell (Ollama) svare."""
import math, pathlib, re
import ollama

MODELL = "llama3.2"          # chat-modell i Ollama (prøv gjerne "gemma2:9b" for bedre norsk)
EMBED = "nomic-embed-text"   # embedding-modell i Ollama
TERSKEL = 0.60               # standard: hvor lik en rutine må være spørsmålet (kan justeres i appen)
KUNNSKAP = pathlib.Path(__file__).parent / "kunnskap"

INGEN_RUTINE = ("Jeg finner ingen rutine for dette. "
                "Meld fra til IT, så hjelper de deg.")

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
                biter.append({"kilde": fil.name, "tittel": tittel, "tekst": del_.strip()})
    return biter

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

    def svar(self, sporsmal, bruk_ai=False, terskel=TERSKEL):
        scoret = self.finn(sporsmal)
        treff = [b for s, b in scoret if s >= terskel]
        poeng = [round(s, 2) for s, _ in scoret]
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
