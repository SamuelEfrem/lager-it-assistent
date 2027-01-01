# 📦 Lager-IT-assistent (demo)

En chatbot som hjelper lageransatte med vanlige IT-problemer: skannere, etikettskrivere,
nettverk, sikkerhet og feil på robotporter. Den svarer på norsk med steg-for-steg-løsninger.

**Hvorfor lokal AI?** Modellen kjører med Ollama på egen maskin, så ingen bedriftsdata
sendes til eksterne tjenester.

**Offisielle rutiner ordrett:** Som standard finner AI-en riktig rutine, og assistenten viser den ordrett. Da kan den ikke finne på steg. Man kan slå på AI-omskriving i sidepanelet.

**Ingen oppdiktede svar:** Finner assistenten ingen relevant rutine, svarer den bare at man skal melde fra til IT, uten å spørre språkmodellen.

**Slik virker det (RAG):** Rutinene ligger som tekstfiler i `kunnskap/`. Når noen spør,
finner assistenten de mest relevante rutinene og lar språkmodellen svare ut fra dem.
Nye rutiner legges til ved å lage en ny `.md`-fil, uten å endre koden.

## Kom i gang
1. Installer Ollama fra ollama.com
2. Last ned modellene:
   ```
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ```
3. Installer Python-pakkene:
   ```
   pip install -r requirements.txt
   ```
4. Start appen:
   ```
   python -m streamlit run app.py
   ```

## Videre ideer
- Logge hvilke feil som skjer oftest, og vise det i et dashbord
- Koble til et ticketsystem så saker opprettes automatisk
- Støtte for flere språk for ansatte som ikke snakker norsk

*Alle rutiner og eksempler er laget for demoen og tilhører ingen bedrift.*
