# Abyssal Tide — Sprint 1

Gruppo 3 · Ingegneria del Software

Questa cartella contiene **solo il codice realizzato nello Sprint 1**. Le funzioni degli sprint
successivi (creature, combattimento, basi, crediti, pressione, salvataggi…) non ci sono.

## Cosa c'è nello Sprint 1

| Storia | Cosa fa |
|---|---|
| SCRUM-30 – Setup | Struttura del progetto a livelli, game loop, test automatici |
| SCRUM-10 – US-01 Movimento | Il sottomarino si muove nell'oceano 3D: avanti/indietro, virata, sali/scendi |
| SCRUM-11 – US-02 Ossigeno | Cala in immersione, si ricarica in superficie, avviso sotto il 25%, a zero la partita finisce |
| SCRUM-25 – US-16 Pausa | Esc o P mette in pausa e riprende |

In più c'è la schermata iniziale e la schermata di fine partita con "Nuova partita".

## Comandi

| Tasto | Azione |
|---|---|
| W / S (o frecce) | spinta avanti / indietro |
| A / D (o frecce) | virata |
| Spazio / E | sali |
| Shift / Q | scendi |
| Esc / P | pausa |
| Invio | inizia / nuova partita |

## Come avviarlo

```bash
python3 -m venv .venv
source .venv/bin/activate          # su Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py                     # --finestra per giocare in finestra
```

Su Mac si può anche fare doppio clic su `Avvia Abyssal Tide.command`, su Windows su `Avvia Abyssal Tide.bat`.

## Test

```bash
python -m pytest            # 63 test
python -m pytest --cov      # copertura della logica (minimo 90%)
```

## Struttura

```
abyssal_tide/
  core/            game loop, macchina a stati, bus degli eventi
  config/          numeri del gioco (velocità, ossigeno…)
  domain/          regole: fisica del sottomarino, stati, serbatoio dell'ossigeno
  application/     GameSession (la partita) ed elenco degli eventi
  infrastructure/  tastiera e grafica 3D (Ursina)
  presentation/    HUD e schermate
tests/             test con pytest
```

## Design pattern usati

- **Game Loop** (`core/game_loop.py`): logica a passo fisso (60 Hz), grafica a ogni frame.
- **Facade** (`application/game_session.py`): `GameSession` è l'unico punto d'accesso alle regole.
- **Observer** (`core/event_bus.py`): la partita pubblica eventi (`oxygen:changed`, `oxygen:low`…), l'HUD li ascolta.
- **Factory** (`infrastructure/render/models.py`, `meshes.py`): funzioni che costruiscono i modelli 3D.
- **State** (`core/state_machine.py`): stati della partita (titolo, in gioco, pausa, fine) e del sottomarino (in superficie / in immersione).
- **MVC**: modello (domain + application), vista (render + presentation), controller (input + app).

Gli screenshot in `docs/screenshots/` mostrano il gioco così com'è alla fine dello Sprint 1.
