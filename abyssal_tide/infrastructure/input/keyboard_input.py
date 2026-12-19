"""Adapter tastiera (Ursina).

Mantiene lo stato dei tasti tenuti premuti (per il movimento, letto a ogni passo fisso)
e invoca handler "one-shot" per le azioni discrete (pausa, conferma) — una forma
leggera di Command Pattern. Il dominio vede solo ControlInput.
"""

from ursina import Entity, held_keys

from .control_mapping import DEFAULT_BINDINGS, resolve_control_input


class KeyboardInput(Entity):
    def __init__(self, bindings=None):
        super().__init__(name='tastiera', ignore_paused=True)
        self.bindings = bindings or DEFAULT_BINDINGS
        self.handlers = {}

    def on_pressed(self, action, handler):
        self.handlers.setdefault(action, []).append(handler)

    def held_actions(self):
        return {action for key, action in self.bindings.items() if held_keys[key]}

    def is_held(self, action):
        return action in self.held_actions()

    def read(self):
        return resolve_control_input(self.held_actions())

    def input(self, key):  # chiamato da Ursina per ogni tasto
        action = self.bindings.get(key)
        if action is None:
            return
        for handler in self.handlers.get(action, []):
            handler()
