"""Composition Root: l'unico punto in cui si istanziano le implementazioni concrete
e si collegano i livelli (Dependency Injection manuale, senza framework).

Avvio:  python -m abyssal_tide [--seed N]
"""
import argparse
import math
import os
import runpy
import sys
import time as wall_time

from ursina import Entity, Text, Ursina, application, camera, color, invoke, scene, window
from ursina import time as ursina_time

from .application.game_session import GameSession
from .config.game_config import DEFAULT_CONFIG
from .core.game_loop import GameLoop
from .core.rng import create_seeded_random
from .domain.physics.submarine_body import NO_INPUT
from .infrastructure.input.keyboard_input import KeyboardInput
from .infrastructure.screen import usable_area
from .infrastructure.render.ocean_renderer import OceanRenderer
from .infrastructure.render.shading import configure_shading, verify_shader
from .infrastructure.render.three3d import to_world
from .presentation.hud import Hud
from .presentation.panels import Panels
from .presentation.ui_kit import FONT, register_fonts

OCEAN_FOV = 65


def set_vertical_fov(vertical):
    """Come la PerspectiveCamera originale: il campo visivo indicato è verticale."""
    h = 2 * math.degrees(math.atan(math.tan(math.radians(vertical / 2)) * window.aspect_ratio))
    camera.perspective_lens.set_fov(h, vertical)


def parse_args(argv):
    p = argparse.ArgumentParser(prog='abyssal_tide', description='Abyssal Tide — videogioco 3D')
    p.add_argument('--seed', type=int, default=None, help='seme del mondo (stesso seme, stesso mondo)')
    p.add_argument('--fullscreen', action='store_true', help='avvia a schermo intero')
    p.add_argument('--finestra', action='store_true', help='finestra 1280×720 invece che a tutta pagina')
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    seed = args.seed if args.seed is not None else int(wall_time.time() * 1000) & 0x7FFFFFFF

    # Finestra: di base occupa tutta l'area utile dello schermo; --finestra la apre a 1280×720.
    from panda3d.core import AntialiasAttrib, loadPrcFileData
    loadPrcFileData('', 'framebuffer-multisample 1\nmultisamples 4')  # bordi 3D più nitidi (se supportato)
    area = None if (args.fullscreen or args.finestra) else usable_area()
    if area:
        win_x, win_y, win_w, win_h = area
        app = Ursina(title='Abyssal Tide', borderless=False, development_mode=False, size=(win_w, win_h),
                     position=(win_x, win_y), vsync=True)
    else:
        app = Ursina(title='Abyssal Tide', borderless=False, development_mode=False, size=(1280, 720),
                     fullscreen=args.fullscreen, vsync=True)
    application.base.render.setAntialias(AntialiasAttrib.MMultisample)
    window.exit_button.visible = False
    window.fps_counter.enabled = False
    register_fonts()
    Text.default_resolution = 1080 * Text.size * 4  # glifi dei testi più definiti

    def look_at(target):
        """Orienta la camera con l'alto sempre verso +Y: niente rollio che si accumula girando."""
        from panda3d.core import Point3, Vec3 as PVec3
        camera.lookAt(scene, Point3(*target), PVec3(0, 1, 0))

    if sys.platform == 'darwin' and area:
        # Sui Mac con schermo Retina Panda3D 1.10 parte con la scala sbagliata finché la finestra non viene
        # ridimensionata: la ridimensioniamo noi alla misura dell'area utile (in punti, misurata con AppKit).
        def refresh_window():
            window.size = (win_w - 1, win_h)
            invoke(lambda: (setattr(window, 'size', (win_w, win_h)), setattr(window, 'position', (win_x, win_y))),
                   delay=0.15)
        invoke(refresh_window, delay=0.3)
    Text.default_font = FONT
    camera.clip_plane_near = 0.1
    camera.clip_plane_far = 1000

    session = GameSession(DEFAULT_CONFIG, create_seeded_random(seed))

    gsg = application.base.win.getGsg()
    print(f"[Abyssal Tide] OpenGL: {gsg.getDriverRenderer()} {gsg.getDriverVersion()} · illuminazione: "
          f"{configure_shading(gsg)}")
    invoke(verify_shader, delay=1.0)
    ocean = OceanRenderer(scene, DEFAULT_CONFIG.world)

    # --- Interfaccia ------------------------------------------------------------
    def toggle_interior():
        # 'panels' viene creato più sotto: la funzione lo legge solo quando viene chiamata
        if panels.is_open:
            panels.close()
        session.toggle_interior()

    actions = {
        'start': session.start,
        'resume': session.toggle_pause,
        'interior': toggle_interior,
        'new_run': session.new_run,
        'quit': application.quit,
    }
    hud = Hud(session.events, actions)
    panels = Panels(session, session.events)

    # --- Comandi ----------------------------------------------------------------
    def confirm():
        if session.state == 'TITLE':
            session.start()
        elif session.state == 'RUN_OVER':
            session.new_run()

    def back():
        if panels.is_open:
            panels.close()
        elif session.state == 'INTERIOR':
            toggle_interior()
        else:
            session.toggle_pause()

    keyboard = KeyboardInput()
    keyboard.on_pressed('confirm', confirm)
    keyboard.on_pressed('pause', back)
    keyboard.on_pressed('interior', toggle_interior)

    # --- Game loop ------------------------------------------------------------------
    class Callbacks:
        def update(self, dt):
            session.update(dt, NO_INPUT if panels.is_open else keyboard.read())

        def render(self, _alpha, frame_dt):
            ocean.render(session, frame_dt)
            camera.position = to_world(tuple(ocean.camera.position))
            look_at(to_world(tuple(ocean.camera.target)))
            set_vertical_fov(OCEAN_FOV)
            window.color = color.rgb(*ocean.background)
            hud.update_frame(session)

    loop = GameLoop(Callbacks())
    hud.show_state(session.state)
    loop.start()

    class Driver(Entity):
        """Collega il game loop al ciclo di Ursina e mette in pausa quando la finestra perde il focus."""

        def update(self):
            loop.on_frame(ursina_time.dt)
            win = application.base.win
            focused = win.getProperties().getForeground() if win else True
            if not focused and session.state in ('PLAYING', 'INTERIOR'):
                session.toggle_pause()

    Driver()
    # Esposto per i test end-to-end e il debug.
    app.abyssal = {'session': session, 'ocean': ocean,
                   'hud': hud, 'panels': panels, 'seed': seed}
    e2e = os.environ.get('ABYSSAL_E2E')
    if e2e:  # solo per i test end-to-end automatici (screenshot)
        runpy.run_path(e2e, init_globals={'APP': app, **app.abyssal})
    app.run()
