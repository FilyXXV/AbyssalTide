"""Game Loop a passo fisso.

La simulazione avanza sempre a passi di 1/60 di secondo, qualunque sia la velocità del computer:
così la fisica si comporta sempre allo stesso modo. Ogni frame Ursina ci dice quanto tempo è passato
(``frame_sec``); lo accumuliamo e facciamo tanti passi di simulazione quanti ne "stanno" nel tempo accumulato.
Poi si disegna una volta sola.

Se un frame dura troppo (finestra trascinata, computer bloccato) il tempo viene limitato a 0.25 s,
altrimenti il gioco proverebbe a recuperare tutto in una volta e si bloccherebbe ("spirale della morte").

``callbacks`` è un oggetto con due metodi: ``update(dt)`` (simulazione) e ``render(alpha, frame_dt)`` (disegno).
"""


class GameLoop:
    def __init__(self, callbacks, fixed_dt=1 / 60, max_frame_sec=0.25):
        if fixed_dt <= 0:
            raise ValueError('fixed_dt deve essere > 0')
        if max_frame_sec < fixed_dt:
            raise ValueError('max_frame_sec deve essere >= fixed_dt')
        self.callbacks = callbacks
        self.fixed_dt = fixed_dt
        self.max_frame_sec = max_frame_sec
        self.accumulator = 0.0  # tempo reale non ancora simulato
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def advance(self, frame_sec):
        """Avanza di ``frame_sec`` secondi reali; restituisce quanti passi di simulazione ha fatto."""
        frame_sec = min(max(frame_sec, 0.0), self.max_frame_sec)
        self.accumulator += frame_sec
        steps = 0
        # 1e-9 evita che piccoli errori di arrotondamento facciano saltare un passo
        while self.accumulator + 1e-9 >= self.fixed_dt:
            self.callbacks.update(self.fixed_dt)
            self.accumulator -= self.fixed_dt
            steps += 1
        self.accumulator = max(0.0, self.accumulator)
        self.callbacks.render(self.accumulator / self.fixed_dt, frame_sec)
        return steps

    def on_frame(self, frame_sec):
        """Chiamato da Ursina a ogni frame. Se il loop è fermo non fa nulla."""
        if not self.running:
            return 0
        return self.advance(frame_sec)
