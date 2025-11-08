# escape_virtual.py
# Versión corregida: bloqueo de avance hasta completar puzzles, sin retroceso,
# puzzle2 reubicado para verse completo. Listo para VS Code + carpeta assets/.
import os
print("Directorio actual:", os.getcwd())

import pygame, sys, random
pygame.init()
pygame.mixer.init()
pygame.mixer.music.set_volume(0.5)  # volumen general de la música

pygame.font.init()

# ---------------- 🎵 SONIDOS ----------------
pygame.mixer.init()

# Crear variables vacías por si hay error de carga
SND_DAMAGE = None
SND_BUBBLE = None
SND_WIN = None
SND_LOSE = None

try:
    SND_DAMAGE = pygame.mixer.Sound("sounds/damage.wav")   # sonido al perder vida
    SND_BUBBLE = pygame.mixer.Sound("sounds/bubble.wav")   # sonido al ganar bubble
    SND_WIN = pygame.mixer.Sound("sounds/victory.wav")     # sonido de victoria
    SND_LOSE = pygame.mixer.Sound("sounds/defeat.wav")     # sonido de derrota
    pygame.mixer.music.load("sounds/ambiental.mp3")        # música ambiental
    print("[OK] Sonidos cargados correctamente.")
except Exception as e:
    print(f"[ERROR] Al cargar sonidos: {e}")

# Configurar volúmenes (si se cargaron bien)
if SND_DAMAGE: SND_DAMAGE.set_volume(0.8)
if SND_BUBBLE: SND_BUBBLE.set_volume(0.8)
if SND_WIN: SND_WIN.set_volume(0.8)
if SND_LOSE: SND_LOSE.set_volume(0.8)
pygame.mixer.music.set_volume(0.4)

# Reproducir música ambiental en loop infinito
try:
    pygame.mixer.music.play(-1)
except:
    print("[WARN] No se pudo reproducir música ambiental.")


# ---------------- CONFIG ----------------
W, H = 900, 600
FPS = 60
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Escape del Mundo Virtual")
clock = pygame.time.Clock()

# ---------------- COLORES (bordó / rosa fuerte + contrastes) ----------------
BORDO = (168, 75, 111)         # #a84b6f (casillas)
BORDO_DARK = (120, 35, 70)
ROSA = (230, 100, 150)
BG_DARK = (18, 18, 28)
CARD = (36, 36, 48)
YELLOW = (255, 220, 80)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (70, 180, 120)
RED = (200, 60, 60)

# ---------------- FUENTES ----------------
FONT = pygame.font.SysFont("arial", 20)
TITLE = pygame.font.SysFont("arial", 36, bold=True)
SMALL = pygame.font.SysFont("arial", 16)

# ---------------- 🎨 SECCIÓN DE IMÁGENES (ASSETS) ----------------
ASSETS = {
    # ICONOS
    "vida": "assets/vida.png",
    "bubble_icon": "assets/bubble_icon.png",
    # PERSONAJE
    "caine": "assets/caine.png",
    # BACKGROUNDS (poner PNGs en assets/)
    "bg_menu": "assets/fondo_inicio.png",
    "bg_intro1": "assets/intro1.png",
    "bg_intro2": "assets/intro2.png",
    "bg_intro3": "assets/intro3.png",
    "bg_lvl1": "assets/habitacion1.png",
    "bg_lvl2": "assets/habitacion2.png",
    "bg_lvl3": "assets/habitacion3.png",
    "bg_win": "assets/victoria.png",
    "bg_lose": "assets/derrota.png"
}

# ---------------- CARGA DE IMÁGENES CON DEBUG ----------------
def load_img_safe(path, size=None):
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.scale(img, size)
        print(f"[OK] Imagen cargada: {path}")
        return img
    except Exception as e:
        print(f"[ERROR] No se pudo cargar {path}: {e}")
        return None

IMG_VIDA = load_img_safe(ASSETS["vida"], (30, 30))
IMG_BUBBLE = load_img_safe(ASSETS["bubble_icon"], (24, 24))
IMG_CAINE = load_img_safe(ASSETS["caine"], (240, 240))

IMG_BG = {}
for clave, ruta in ASSETS.items():
    if clave.startswith("bg_"):
        IMG_BG[clave] = load_img_safe(ruta, (W, H))

print("Cargadas:", [k for k, v in IMG_BG.items() if v])

# ---------------- DATOS DEL JUEGO ----------------
MAX_VIDAS = 3
player_vidas = MAX_VIDAS
player_bubbles = 0

# Estados
STATE_MENU = "menu"
STATE_INTRO = "intro"   # track intro_page
STATE_ROOM = "room"     # track room number
STATE_WIN = "win"
STATE_LOSE = "lose"

state = STATE_MENU
intro_page = 1
room = 1

# ---------------- Puzzles/Contenido ----------------
# Puzzle 1 (fijo)
P1_QUESTIONS = [
    {"q": "¿Cuál es la capital de Francia?", "opts": ["París", "Londres", "Berlín"], "a": 0},
    {"q": "¿Quién pintó La Mona Lisa?", "opts": ["Van Gogh", "Leonardo Da Vinci", "Picasso"], "a": 1},
    {"q": "¿Qué colores tiene la bandera de México?", "opts": ["Verde-blanco-rojo", "Azul-blanco-rojo", "Negro-blanco-rojo"], "a": 0}
]
p1_index = 0
p1_msg = ""
p1_done = False

# Puzzle 2 (frase con slots)
TARGET_PHRASE = ["No", "vas", "a", "escapar,", "lograrlo", "no", "podrás."]
p2_blocks = []
p2_slots = []
p2_confirm_msg = ""
p2_confirmed = False
p2_done = False
# BOTÓN INVISIBLE CONFIRMAR (x, y, w, h)
BTN_CONFIRM = (350, 500, 200, 60)

# Puzzle 3 (adivinanza)
P3_RIDDLE = "Tiene agujas pero no pincha, da la hora sin fallar."
P3_ANSWER = "reloj"
p3_input_text = ""
p3_active = False
p3_msg = ""
p3_done = False

# BOTÓN INVISIBLE INICIO
BTN_START = (W//2 - 100, H//2 - 40, 200, 80)

# Mensaje temporal para avisos (cuando intentan avanzar sin terminar)
message_text = ""
message_timer = 0  # frames remaining to show message (~60 = 1s)

# ---------------- FUNCIONES UI ----------------
def draw_text_center(text, y, font=TITLE, color=WHITE):
    surf = font.render(text, True, color)
    screen.blit(surf, surf.get_rect(center=(W//2, y)))

def draw_lives(x=10, y=10):
    for i in range(player_vidas):
        ix = x + i * 36
        if IMG_VIDA:
            screen.blit(IMG_VIDA, (ix, y))
        else:
            # fallback simple heart
            pygame.draw.circle(screen, RED, (ix+15, y+15), 12)
            pygame.draw.rect(screen, RED, (ix+5, y+15, 20, 8))

def draw_bubble_counter(x=10, y=50):
    if IMG_BUBBLE:
        screen.blit(IMG_BUBBLE, (x, y))
    else:
        pygame.draw.circle(screen, YELLOW, (x+12, y+12), 10)
    txt = FONT.render(f"x {player_bubbles}", True, WHITE)
    screen.blit(txt, (x + 36, y+2))

def point_in_rect(pt, rect):
    x, y = pt
    rx, ry, rw, rh = rect
    return rx <= x <= rx + rw and ry <= y <= ry + rh

# ---------------- P2 SETUP (ajustado para caber en 900x600) ----------------
def setup_puzzle2():
    global p2_blocks, p2_slots, p2_confirm_msg, p2_confirmed
    p2_blocks = []
    p2_slots = []
    p2_confirm_msg = ""
    p2_confirmed = False

    total_slots = len(TARGET_PHRASE)
    # ajustar slot_w dinámicamente para que quepan en pantalla
    spacing = 8
    max_total_w = W - 160
    slot_w = min(140, (max_total_w - spacing*(total_slots-1)) // total_slots)
    slot_h = 48
    start_x = (W - (slot_w * total_slots + spacing * (total_slots - 1))) // 2
    y_slots = 200  # más alto para que todo quepa
    for i in range(total_slots):
        rx = start_x + i * (slot_w + spacing)
        p2_slots.append(pygame.Rect(rx, y_slots, slot_w, slot_h))

    # bloques - mostrar abajo, compactados
    words = TARGET_PHRASE.copy()
    random.shuffle(words)
    p2_blocks = []
    # calcular posiciones para bloques en una o dos filas según cantidad
    per_row = min(total_slots, 4)
    start_x2 = 60
    y_blocks = 340  # más arriba que antes
    gap_x = 140
    for i, w in enumerate(words):
        row = i // per_row
        col = i % per_row
        bx = start_x2 + col * gap_x
        by = y_blocks + row * 70
        r = pygame.Rect(bx, by, min(130, slot_w+10), 48)
        p2_blocks.append({
            "word": w,
            "rect": r,
            "dragging": False,
            "offset": (0,0),
            "slot_index": None
        })

# ---------------- CHEQUEO P2 ----------------
def check_puzzle2_answer():
    assigned = [None] * len(p2_slots)
    for b in p2_blocks:
        if b["slot_index"] is not None and 0 <= b["slot_index"] < len(p2_slots):
            assigned[b["slot_index"]] = b["word"]
    if None in assigned:
        return False, "Completa todas las casillas antes de confirmar."
    if [w.lower().strip() for w in assigned] == [w.lower().strip() for w in TARGET_PHRASE]:
        return True, "Frase correcta. Bubble conseguido."
    else:
        return False, "Frase incorrecta."

# ---------------- RESET / INIT ----------------
def reset_puzzle1():
    global p1_index, p1_msg, p1_done
    p1_index = 0
    p1_msg = ""
    p1_done = False

def reset_game():
    global player_vidas, player_bubbles, state, intro_page, room
    global p3_input_text, p3_active, p3_msg, p3_done
    player_vidas = MAX_VIDAS
    player_bubbles = 0
    state = STATE_MENU
    intro_page = 1
    room = 1
    reset_puzzle1()
    setup_puzzle2()
    p3_input_text = ""
    p3_active = False
    p3_msg = ""
    p3_done = False
    global p2_done
    p2_done = False

reset_game()
setup_puzzle2()

# ---------------- MAIN LOOP ----------------
dragging_block = None

while True:
    dt = clock.tick(FPS)
    mx, my = pygame.mouse.get_pos()

    # decrementar temporizador de mensajes
    if message_timer > 0:
        message_timer -= 1
        if message_timer == 0:
            message_text = ""

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()

        # ---- ESTADO MENU ----
        if state == STATE_MENU:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if point_in_rect((mx, my), BTN_START):
                    state = STATE_INTRO
                    intro_page = 1
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    state = STATE_INTRO
                    intro_page = 1

        # ---- ESTADO INTRO ----
        elif state == STATE_INTRO:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    intro_page += 1
                    if intro_page > 3:
                        state = STATE_ROOM
                        room = 1
                # ← NO permitimos retroceder la intro? sí se permite en esta parte original,
                # pero pediste que NO se retroceda nunca en habitaciones; intro puede retroceder si querés.
                elif event.key == pygame.K_LEFT:
                    intro_page -= 1
                    if intro_page < 1: intro_page = 1

        # ---- ESTADO ROOM ----
        elif state == STATE_ROOM:
            # SOLO permitir mover a la derecha si el puzzle actual está completado
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    # permitir avanzar solo si el puzzle actual está done
                    if room == 1:
                        if p1_done:
                            if room < 3: room += 1
                        else:
                            message_text = "Primero completá las 3 preguntas."
                            message_timer = FPS * 2
                    elif room == 2:
                        if p2_done:
                            if room < 3: room += 1
                        else:
                            message_text = "Antes completa la frase (corroborar 'Confirmar')."
                            message_timer = FPS * 2
                    elif room == 3:
                        if p3_done:
                            # llegó al final
                            state = STATE_WIN
                        else:
                            message_text = "Primero resuelve la adivinanza."
                            message_timer = FPS * 2
                # Ignoramos por completo la flecha izquierda para que no se pueda retroceder.
                # elif event.key == pygame.K_LEFT: pass

            # --- eventos específicos por habitación ---
            if room == 1:
                # puzzle 1: responder con 1/2/3, y p1_done se pone True al terminar las 3
                if event.type == pygame.KEYDOWN and p1_index < len(P1_QUESTIONS):
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                        chosen = int(pygame.key.name(event.key)) - 1
                        correct = P1_QUESTIONS[p1_index]["a"]
                        if chosen == correct:
                            p1_msg = "¡Correcto!"
                            player_bubbles += 1
                        else:
                            p1_msg = "Incorrecto"
                            player_vidas -= 1
                            if SND_DAMAGE: SND_DAMAGE.play()
                        p1_index += 1
                        if p1_index >= len(P1_QUESTIONS):
                            p1_done = True
                            # no avanzamos automáticamente aquí, el jugador puede usar → (si quiere),
                            # pero según tu pedido, preferías avance automático cuando se responde correctamente.
                            # Como p1 tiene mezcla de aciertos/errores, vamos a avanzar automáticamente SOLO si
                            # queremos. El pedido original dijo "avanza automáticamente si responde correctamente el puzzle completo".
                            # Aquí, para evitar confusión, vamos a hacer: si p1_index >= len -> avanzar a room 2 automáticamente.
                            room = 2
                            setup_puzzle2()
                        if player_vidas <= 0:
                            state = STATE_LOSE

            elif room == 2:
                # puzzle2 drag & drop + confirm invisible
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # iniciar drag si clic en bloque
                    for b in p2_blocks:
                        if b["rect"].collidepoint((mx, my)):
                            b["dragging"] = True
                            dragging_block = b
                            bx, by = b["rect"].topleft
                            b["offset"] = (mx - bx, my - by)
                            if b["slot_index"] is not None:
                                b["slot_index"] = None
                            break
                    # clic en confirmar?
                    if point_in_rect((mx, my), BTN_CONFIRM):
                        ok, msg = check_puzzle2_answer()
                        p2_confirm_msg = msg
                        if ok:
                            player_bubbles += 1
                            if SND_BUBBLE: SND_BUBBLE.play()
                            p2_confirmed = True
                            p2_done = True
                            p2_confirm_msg = "Frase correcta. Avanzando..."
                            # avanzar automáticamente a room 3
                            room = 3
                        else:
                            player_vidas -= 1
                            if player_vidas <= 0:
                                state = STATE_LOSE
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if dragging_block:
                        placed = False
                        for i, slot in enumerate(p2_slots):
                            if slot.collidepoint((mx, my)):
                                dragging_block["rect"].topleft = (slot.x + (slot.width - dragging_block["rect"].width)//2,
                                                                  slot.y + (slot.height - dragging_block["rect"].height)//2)
                                dragging_block["slot_index"] = i
                                placed = True
                                break
                        if not placed:
                            dragging_block["slot_index"] = None
                        dragging_block["dragging"] = False
                        dragging_block = None
                if event.type == pygame.MOUSEMOTION:
                    if dragging_block and dragging_block["dragging"]:
                        offx, offy = dragging_block["offset"]
                        dragging_block["rect"].topleft = (mx - offx, my - offy)

            elif room == 3:
                # puzzle3: adivinanza
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_t:
                        p3_active = True
                    elif event.key == pygame.K_RETURN and p3_active:
                        guess = p3_input_text.strip().lower()
                        if guess == P3_ANSWER:
                            p3_msg = "¡Correcto! Bubble conseguido."
                            player_bubbles += 1
                            p3_done = True
                            # pasar a victoria automático
                            state = STATE_WIN
                            pygame.mixer.music.stop()
                            if SND_WIN: SND_WIN.play()
                            state = STATE_WIN
                        else:
                            p3_msg = "Incorrecto"
                            player_vidas -= 1
                            if player_vidas <= 0:
                                state = STATE_LOSE
                                pygame.mixer.music.stop()
                            if SND_LOSE: SND_LOSE.play()
                            state = STATE_LOSE
                        p3_input_text = ""
                        p3_active = False
                if event.type == pygame.KEYDOWN and p3_active:
                    if event.key == pygame.K_BACKSPACE:
                        p3_input_text = p3_input_text[:-1]
                    elif event.key == pygame.K_RETURN:
                        pass
                    else:
                        if len(event.unicode) == 1 and ord(event.unicode) >= 32:
                            p3_input_text += event.unicode

        # ---- WIN / LOSE ----
        elif state in (STATE_WIN, STATE_LOSE):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                reset_game()

    # ---------------- LÓGICA EXTRA ----------------
    # snap blocks to slots when assigned
    for b in p2_blocks:
        if b["slot_index"] is not None:
            si = b["slot_index"]
            if 0 <= si < len(p2_slots):
                slot = p2_slots[si]
                b["rect"].topleft = (slot.x + (slot.width - b["rect"].width) // 2,
                                     slot.y + (slot.height - b["rect"].height) // 2)

    # ---------------- DIBUJO ----------------
    screen.fill(BG_DARK)

    if state == STATE_MENU:
        if IMG_BG.get("bg_menu"):
            screen.blit(IMG_BG["bg_menu"], (0, 0))
        else:
            screen.fill((28, 8, 20))
            pygame.draw.rect(screen, BORDO_DARK, (80, 80, W - 160, H - 160), border_radius=18)
            draw_text_center("ESCAPE DEL MUNDO VIRTUAL", 160, TITLE, WHITE)
            draw_text_center("Colocá tu imagen con la palabra 'Empezar' y hacé clic en el centro", 220, FONT, WHITE)
        # debug: mostrar rect botón (descomenta si querés)
        # pygame.draw.rect(screen, (255,0,0), BTN_START, 2)

    elif state == STATE_INTRO:
        key_name = f"bg_intro{intro_page}"
        if IMG_BG.get(key_name):
            screen.blit(IMG_BG[key_name], (0, 0))
        else:
            screen.fill(CARD)
            draw_text_center(f"INTRODUCCIÓN ({intro_page}/3)", 80, TITLE, WHITE)
            lines = [
                "Recibiste un casco de realidad virtual de un viejo amigo.",
                "Al ponértelo, fuiste transportada a un mundo tipo circo digital.",
                "Tu objetivo: superar 3 desafíos y conseguir la llave."
            ]
            y = 160
            for ln in lines:
                txt = FONT.render(ln, True, WHITE)
                screen.blit(txt, (80, y)); y += 36
            if intro_page == 3 and IMG_CAINE:
                screen.blit(IMG_CAINE, (W - 280, 140))
        hint = SMALL.render("Usá → para avanzar la introducción. ← queda desactivada en habitaciones.", True, WHITE)
        screen.blit(hint, (20, H - 36))

    elif state == STATE_ROOM:
        bg_key = f"bg_lvl{room}"
        if IMG_BG.get(bg_key):
            screen.blit(IMG_BG[bg_key], (0, 0))
        else:
            screen.fill(BG_DARK)
            pygame.draw.rect(screen, CARD, (40, 60, W-80, H-140), border_radius=12)
            draw_text_center(f"HABITACIÓN {room}", 100, TITLE, WHITE)

        # HUD
        draw_lives()
        draw_bubble_counter()

        # mensaje temporal arriba derecha
        if message_text:
            mt = SMALL.render(message_text, True, YELLOW)
            screen.blit(mt, (W - mt.get_width() - 20, 80))

        # contenido por habitación
        if room == 1:
            if p1_index < len(P1_QUESTIONS):
                q = P1_QUESTIONS[p1_index]
                q_surf = FONT.render(q["q"], True, WHITE)
                screen.blit(q_surf, (80, 160))
                for i, opt in enumerate(q["opts"]):
                    opt_surf = SMALL.render(f"{i+1}) {opt}", True, WHITE)
                    screen.blit(opt_surf, (100, 220 + i*40))
                hint = SMALL.render("Presioná 1 / 2 / 3 para responder.", True, WHITE)
                screen.blit(hint, (80, H - 80))
            else:
                done = SMALL.render("Puzzle 1 completado. → para continuar (si querés).", True, YELLOW)
                screen.blit(done, (80, 200))
            if p1_msg:
                mm = SMALL.render(p1_msg, True, YELLOW)
                screen.blit(mm, (W - mm.get_width() - 20, 80))

        elif room == 2:
            instruct = SMALL.render("Arrastrá las palabras a las casillas. Hacé clic en 'Confirmar' (zona invisible) cuando termines.", True, WHITE)
            screen.blit(instruct, (60, 160))
            # dibujar slots (casillas bordó)
            for slot in p2_slots:
                pygame.draw.rect(screen, BORDO, slot, border_radius=8)
            # dibujar bloques
            for b in p2_blocks:
                rect = b["rect"]
                pygame.draw.rect(screen, ROSA if not b["dragging"] else (255, 160, 190), rect, border_radius=8)
                word_s = FONT.render(b["word"], True, BLACK)
                screen.blit(word_s, word_s.get_rect(center=rect.center))
            # opcional: marcar zona confirmar para debug
            # pygame.draw.rect(screen, (0,255,0), BTN_CONFIRM, 2)
            if p2_confirm_msg:
                s = SMALL.render(p2_confirm_msg, True, YELLOW)
                screen.blit(s, (W - s.get_width() - 20, 80))

        elif room == 3:
            riddle_s = FONT.render(P3_RIDDLE, True, WHITE)
            screen.blit(riddle_s, (80, 160))
            # cuadro blanco visible para input
            input_rect = pygame.Rect(80, 350, 600, 40)
            pygame.draw.rect(screen, WHITE, input_rect)
            txtsurf = FONT.render(p3_input_text, True, BLACK)
            screen.blit(txtsurf, (input_rect.x + 8, input_rect.y + 6))
            hint = SMALL.render("Presioná 't' para activar el cuadro y escribe. ENTER para enviar.", True, WHITE)
            screen.blit(hint, (80, 410))
            if p3_msg:
                s = SMALL.render(p3_msg, True, YELLOW)
                screen.blit(s, (W - s.get_width() - 20, 80))

    elif state == STATE_WIN:
        if IMG_BG.get("bg_win"):
            screen.blit(IMG_BG["bg_win"], (0, 0))
        else:
            screen.fill((8, 40, 20))
            draw_text_center("¡VICTORIA!", 180, TITLE, GREEN)
            draw_text_center("Conseguiste la llave y escapaste del mundo virtual.", 240, FONT, WHITE)
        hint = SMALL.render("Presioná ENTER para volver al menú.", True, WHITE)
        screen.blit(hint, (W//2 - hint.get_width()//2, H - 80))

    elif state == STATE_LOSE:
        if IMG_BG.get("bg_lose"):
            screen.blit(IMG_BG["bg_lose"], (0, 0))
        else:
            screen.fill((50, 10, 10))
            draw_text_center("DERROTA", 180, TITLE, RED)
            draw_text_center("Perdiste todas las vidas y no lograste escapar.", 240, FONT, WHITE)
        hint = SMALL.render("Presioná ENTER para volver al menú.", True, WHITE)
        screen.blit(hint, (W//2 - hint.get_width()//2, H - 80))

    pygame.display.flip()