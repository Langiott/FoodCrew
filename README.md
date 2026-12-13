<div align="center">

# 🍴 FoodCrew

**La classifica dei ristoranti del tuo gruppo di amici.**
Andate a cena, votate, e scoprite qual è davvero il posto migliore.

![Classifica](docs/screenshots/classifica.png)

</div>

---

## Cos'è

FoodCrew è una web app per gruppi di amici che vanno a mangiare insieme.
Raccoglie in un unico posto la lista dei ristoranti del gruppo, i voti di ciascuno
dopo ogni cena e una classifica sempre aggiornata.

- **Mappa:** tutti i locali del gruppo su OpenStreetMap, con il voto medio sul segnaposto.
- **Votazioni:** dopo una cena un admin crea una votazione e invita i membri. Ognuno vota dal telefono.
- **Classifica e statistiche:** chi è in testa, quanto si spende, chi è il critico più severo.
- **Funziona su PC e telefono.** Si può anche installare sul telefono come app, con le notifiche.
- **Gratis:** usa OpenStreetMap e i link di Google Maps, senza API a pagamento.

---

## Le schermate

### Mappa e lista dei ristoranti
Ogni locale ha un segnaposto con il voto medio. I locali grigi non sono ancora stati votati.
Si possono cercare per nome e filtrare per tipo di cucina o per "già visitati" e "da provare".

![Mappa](docs/screenshots/mappa.png)

### Scheda del ristorante
Si apre cliccando un ristorante e mostra:
- foto, tipo di cucina, città e distanza dalla città del gruppo;
- link a Google Maps e TripAdvisor;
- medie dei voti e voto di ogni membro.

![Scheda ristorante](docs/screenshots/ristorante.png)

### Classifica del gruppo
Si ordina per esperienza, qualità/prezzo, numero di voti o prezzo. Si filtra per tipo di cucina.
Per ogni locale si vede anche quanti hanno votato sul totale degli invitati, per esempio 4/10.

![Classifica](docs/screenshots/classifica.png)

### Statistiche
Le statistiche principali:
- media per tipo di cucina;
- distribuzione dei voti;
- locali per fascia di prezzo;
- chi recensisce di più;
- chi è il più generoso e chi il più severo.

![Statistiche](docs/screenshots/statistiche.png)

### Votazioni in corso
Ogni votazione mostra quanti voti mancano. Ogni invitato è un pallino: verde se ha già votato, grigio se no.
**Una votazione si chiude da sola quando hanno votato tutti gli invitati.**

![Votazioni](docs/screenshots/votazioni.png)

### Il voto: "Com'è andata?"
| Voce | Scala |
|---|---|
| Esperienza | 0–10 (stelle con mezzi punti o numero) |
| Qualità / prezzo | 0–10 |
| Prezzo | da € a €€€€€ |
| Commento e prezzo a persona | facoltativi |

![Voto](docs/screenshots/voto.png)

### Nuova votazione (admin)
1. Si scrive il nome del ristorante e si preme **Apri Google Maps**.
2. Su Google Maps si preme **Condividi → Copia link**.
3. Si incolla il link e si preme **Associa**. La posizione esatta finisce sulla mappa.
4. FoodCrew invita tutti i membri presenti nel gruppo. La votazione rimane aperta fino all’ultimo voto, senza scadenza.

![Nuova votazione](docs/screenshots/nuova-votazione.png)

### Attività
Lo storico di tutti i voti. Si può filtrare per singolo ristorante.

![Attività](docs/screenshots/attivita.png)

### Su telefono

<p align="center">
  <img src="docs/screenshots/mobile-mappa.png" width="260" alt="Mappa su telefono">
  <img src="docs/screenshots/mobile-classifica.png" width="260" alt="Classifica su telefono">
  <img src="docs/screenshots/mobile-votazioni.png" width="260" alt="Votazioni su telefono">
</p>

---

## Ruoli

| Ruolo | Cosa può fare |
|---|---|
| **Admin** (anche più di uno) | crea ed elimina votazioni, aggiunge persone, gestisce membri e ristoranti |
| **Membro** | compare nel gruppo, vota quando è invitato, aggiunge ristoranti alla lista |
| **Ospite** | vota da un link condiviso inserendo solo il proprio nome, senza account |

Ogni utente accede con il proprio nome (o numero di telefono) e la propria password.
Poi entra in un gruppo con il link di invito e la password del gruppo.

---

## Avvio in locale

Requisiti: **Python 3.10+**

```bash
pip install -r requirements.txt
python app.py
```

Poi apri <http://localhost:3000>.
Su Windows basta un doppio clic su `AVVIA_FOODCREW.bat`.

Al primo avvio il database `foodcrew.db` è vuoto: registrati e crea un gruppo.

---

## Online gratis su PythonAnywhere

PythonAnywhere ha un piano gratuito: il sito resta acceso anche col PC spento e i dati non si perdono.

1. Crea un account **Beginner** (gratuito) su [pythonanywhere.com](https://www.pythonanywhere.com).
2. Clona il repository: apri **Consoles → Bash** ed esegui
   `git clone <url-del-repo> foodcrew && pip install --user -r foodcrew/requirements.txt`
3. Vai su **Web → Add a new web app → Manual configuration → Python 3.x**.
4. Nel *WSGI configuration file* incolla il contenuto di `wsgi_pythonanywhere.py`, sostituendo `TUONOME` con il tuo username.
5. Premi **Reload**. Il sito è su `https://TUONOME.pythonanywhere.com`.

> Ogni 3 mesi PythonAnywhere chiede di premere *"Run until 3 months from today"* nella tab Web. Arriva una mail di promemoria.

---

## Tecnologie

| | |
|---|---|
| Backend | Python · Flask · SQLite |
| Frontend | HTML · CSS · JavaScript, senza framework |
| Mappe | Leaflet + OpenStreetMap, geocoding con Nominatim |
| Ristoranti | link Google Maps letti dal server per nome e coordinate |
| App | PWA installabile con notifiche push (Web Push / VAPID) |

### Struttura

```
app.py                  server Flask + API + database
static/                 interfaccia (index.html, app.js, style.css, service worker, icone)
storico_a_votazioni.py  trasforma i voti importati in votazioni
wsgi_pythonanywhere.py  configurazione per PythonAnywhere
docs/screenshots/       immagini di questo README
```

I file con dati e segreti (`foodcrew.db`, `.secret_key`, `.vapid.json`, `.data/`) restano solo in locale e sono esclusi dal repository.

---

<div align="center">
Fatto per le cene del gruppo 🍝🍷
</div>
