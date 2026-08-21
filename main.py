import pygame
import sys
import os
import random
import math

# ==========================================
# 1. INISIALISASI & FULLSCREEN CANVAS VIRTUAL
# ==========================================
pygame.init()
pygame.mixer.init()

# Deteksi resolusi monitor/TV untuk layar penuh
info = pygame.display.Info()
SCREEN_W, SCREEN_H = info.current_w, info.current_h
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.FULLSCREEN)
pygame.display.set_caption("Hungry Monkey")

# Canvas Virtual 800x450 (Menskala otomatis ke TV/Monitor tanpa pecah)
WIDTH, HEIGHT = 800, 450
canvas = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()
FPS = 60

# Aturan Utama Permainan
WIN_SCORE = 300
MAX_LIVES = 3

# ==========================================
# 2. DIREKTORI & HELPER LOAD ASET
# ==========================================
BASE_DIR = os.path.dirname(__file__)
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SOUNDS_DIR = os.path.join(BASE_DIR, "sound")


def load_img(filename, size=(80, 80)):
    """Fungsi pembantu untuk memuat dan menskala gambar secara aman."""
    path = os.path.join(ASSETS_DIR, filename)
    if not os.path.exists(path):
        path = path.replace(".png", ".jpg")
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.scale(img, size)


def load_snd(filename, volume=0.5):
    """Fungsi pembantu untuk memuat efek suara secara aman."""
    path = os.path.join(SOUNDS_DIR, filename)
    if os.path.exists(path):
        sound = pygame.mixer.Sound(path)
        sound.set_volume(volume)
        return sound
    return None


# ==========================================
# 3. MEMUAT GAMBAR, SUARA & FONT
# ==========================================
bg_image = pygame.transform.scale(
    pygame.image.load(os.path.join(ASSETS_DIR, "forest_pixel_bg.jpg")).convert(),
    (WIDTH, HEIGHT)
)
title_art = load_img("title_monkey_banana.png", (180, 180))

# Sprite Karakter Monyet
m_idle = load_img("monkey_idle.png")
m_right = load_img("monkey_right.png")
m_jump = load_img("monkey_jump.png")
m_gameover = load_img("monkey_gameover.png", (140, 140))

# 5-Frame Animasi Langkah Lari Monyet
run_frames = [m_right]
for i in range(1, 5):
    f_path = os.path.join(ASSETS_DIR, f"monkey_run{i}.png")
    if os.path.exists(f_path):
        run_frames.append(load_img(f"monkey_run{i}.png"))

r_frames = run_frames
l_frames = [pygame.transform.flip(f, True, False) for f in run_frames]

# Item Game & UI Hati
ITEMS = {
    'banana': load_img("banana.png", (45, 45)),
    'rotten': load_img("rotten_banana.png", (45, 45)),
    'bomb': load_img("bomb.png", (45, 45)),
    'potion': load_img("potion.png", (45, 45)),
    'plus': load_img("plus.png", (45, 45)),
    'bonus_heart': load_img("heart.png", (40, 40))
}
img_heart_ui = load_img("heart.png", (30, 30))

# Efek Suara
s_click = load_snd("click.wav")
s_catch = load_snd("catch.wav")
s_bomb = load_snd("bomb.wav", 0.7)
s_win = load_snd("win.wav", 0.8)
s_over = load_snd("game_over.wav", 0.8)

# Font Teks Pygame
f_title = pygame.font.SysFont("arial", 48, bold=True)
f_big = pygame.font.SysFont("arial", 42, bold=True)
f_sub = pygame.font.SysFont("arial", 30, bold=True)
f_hud = pygame.font.SysFont("arial", 22, bold=True)
f_btn = pygame.font.SysFont("arial", 30, bold=True)
f_pop = pygame.font.SysFont("arial", 20, bold=True)

# System Musik Latar (BGM)
cur_bgm = None


def play_bgm(track):
    """Memutar musik latar (Home BGM atau Gameplay BGM)."""
    global cur_bgm
    if cur_bgm == track:
        return
    filename = "home_bgm.wav" if track == 'HOME' else "gameplay_bgm.wav"
    path = os.path.join(SOUNDS_DIR, filename)
    if os.path.exists(path):
        try:
            pygame.mixer.music.load(path)
            vol = 0.35 if track == 'HOME' else 0.30
            pygame.mixer.music.set_volume(vol)
            pygame.mixer.music.play(-1)
            cur_bgm = track
        except Exception:
            pass


def stop_bgm():
    """Menghentikan musik latar secara total."""
    global cur_bgm
    pygame.mixer.music.stop()
    cur_bgm = None


# Partikel Daun Hutan Melayang
leaves = [
    {
        'x': random.randint(0, WIDTH),
        'y': random.randint(0, HEIGHT),
        'sx': random.uniform(-1.2, -0.4),
        'sy': random.uniform(0.3, 0.9),
        'sz': random.randint(3, 5),
        'sw': random.uniform(0, 6.28)
    }
    for _ in range(25)
]


# ==========================================
# 4. KELAS ITEM & TEKS POPUP
# ==========================================
class Item:
    """Kelas untuk mengontrol item yang jatuh dari langit."""
    def __init__(self, item_type, x, speed):
        self.type = item_type
        self.x = x
        self.y = -45
        self.speed = speed
        self.image = ITEMS[item_type]
        self.rect = self.image.get_rect(topleft=(x, -45))

    def update(self):
        self.y += self.speed
        self.rect.y = int(self.y)

    def draw(self, surface):
        surface.blit(self.image, (self.x, int(self.y)))


class Popup:
    """Kelas untuk efek teks skor melayang saat item ditangkap."""
    def __init__(self, text, x, y, color):
        self.txt = text
        self.x = x
        self.y = y
        self.color = color
        self.life = 50

    def update(self):
        self.y -= 1.3
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            rendered = f_pop.render(self.txt, True, self.color)
            surface.blit(rendered, (self.x, int(self.y)))


# ==========================================
# 5. RESET STATE PERMAINAN
# ==========================================
def reset_game():
    """Mengembalikan status permainan ke kondisi awal."""
    return {
        'state': 'START',
        'px': 100,
        'py': 325,
        'xv': 0,
        'yv': 0,
        'grounded': True,
        'facing_right': True,
        'score': 0,
        'lives': 3,
        'invinc': 0,
        'items': [],
        'popups': [],
        'spawn_t': 0,
        'over': False,
        'win': False,
        'step': 0,
        'idle_t': 0,
        'angle': 0,
        'pulse': 0,
        't_anim': 0
    }


g = reset_game()
btn_play = pygame.Rect(WIDTH // 2 - 115, 320, 230, 60)
play_bgm('HOME')

# ==========================================
# 6. MAIN GAME LOOP UTAMA
# ==========================================
while True:
    clock.tick(FPS)

    # Skala Posisi Kursor Mouse dari TV ke Canvas Virtual 800x450
    raw_mpos = pygame.mouse.get_pos()
    mpos = (
        int(raw_mpos[0] * WIDTH / SCREEN_W),
        int(raw_mpos[1] * HEIGHT / SCREEN_H)
    )

    # --------------------------------------
    # A. EVENT HANDLING (INPUT KEYBOARD & MOUSE)
    # --------------------------------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if g['state'] == 'START' and btn_play.collidepoint(mpos):
                if s_click:
                    s_click.play()
                g['state'] = 'PLAYING'
                play_bgm('GAMEPLAY')
            elif g['over'] or g['win']:
                if s_click:
                    s_click.play()
                g = reset_game()
                play_bgm('HOME')

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

            elif g['state'] == 'START' and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if s_click:
                    s_click.play()
                g['state'] = 'PLAYING'
                play_bgm('GAMEPLAY')

            elif (g['over'] or g['win']) and event.key in (pygame.K_SPACE, pygame.K_r, pygame.K_RETURN):
                if s_click:
                    s_click.play()
                g = reset_game()
                play_bgm('HOME')

            elif g['state'] == 'PLAYING' and event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and g['grounded']:
                g['yv'] = -14.0
                g['grounded'] = False

    # --------------------------------------
    # B. LOGIKA PERMAINAN (GAMEPLAY LOGIC)
    # --------------------------------------
    if g['state'] == 'START':
        g['t_anim'] += 0.05
        play_bgm('HOME')

    elif g['state'] == 'PLAYING':
        if not g['over'] and not g['win']:
            play_bgm('GAMEPLAY')
        else:
            stop_bgm()

        # Cek Kemenangan (Skor Target 300 Poin)
        if g['score'] >= WIN_SCORE and not g['win']:
            g['win'] = True
            stop_bgm()
            if s_win:
                s_win.play()

        if not g['over'] and not g['win']:
            # Pergerakan Monyet
            keys = pygame.key.get_pressed()
            moving = False

            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                g['xv'] -= 1.3
                g['facing_right'] = False
                moving = True
            elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                g['xv'] += 1.3
                g['facing_right'] = True
                moving = True

            g['xv'] *= 0.82
            if abs(g['xv']) > 8.8:
                g['xv'] = 8.8 if g['xv'] > 0 else -8.8
            g['px'] = max(0, min(WIDTH - 80, g['px'] + g['xv']))

            # Gravitasi & Lompatan
            if not g['grounded']:
                g['yv'] += 0.65 if g['yv'] < 0 else 1.20
            g['py'] += g['yv']
            if g['py'] >= 325:
                g['py'] = 325
                g['yv'] = 0
                g['grounded'] = True

            # Durasi Kebal Potion
            if g['invinc'] > 0:
                g['invinc'] -= 1
            prect = pygame.Rect(int(g['px']) + 15, int(g['py']) + 15, 50, 60)

            # Kurva Kesulitan Berdasarkan Skor
            sc = g['score']
            if sc < 50:
                speed, delay, scount, pb, pr = 4.0, 55, 1, 0.75, 0.90
            elif sc < 120:
                speed, delay, scount, pb, pr = 5.5, 45, 1, 0.60, 0.85
            elif sc < 210:
                speed = 8.5 + ((sc - 120) / 90.0) * 2.5
                delay = max(22, int(35 - ((sc - 120) / 90.0) * 13))
                scount = 2 if random.random() < 0.45 else 1
                pb, pr = 0.35, 0.65
            else:
                speed = 11.8 + min(2.5, ((sc - 210) / 90.0) * 2.5)
                delay = max(16, int(24 - ((sc - 210) / 90.0) * 8))
                scount = 2 if random.random() < 0.60 else 1
                pb, pr = 0.30, 0.55

            # Eskalasi Volume BGM
            try:
                vol = 0.30 if sc < 50 else (0.38 if sc < 120 else (0.45 if sc < 210 else 0.52))
                pygame.mixer.music.set_volume(vol)
            except Exception:
                pass

            # Spawning Item Baru
            g['spawn_t'] += 1
            if g['spawn_t'] >= delay:
                g['spawn_t'] = 0
                for _ in range(scount):
                    rv = random.random()
                    if rv < 0.03:
                        itype = 'plus'
                    elif rv < 0.075 and g['invinc'] <= 0:
                        itype = 'potion'
                    elif rv < 0.13 and g['lives'] < MAX_LIVES:
                        itype = 'bonus_heart'
                    else:
                        ir = random.random()
                        itype = 'banana' if ir < pb else ('rotten' if ir < pr else 'bomb')
                    
                    item_spd = speed + random.uniform(-0.5, 0.8)
                    g['items'].append(Item(itype, random.randint(30, WIDTH - 75), item_spd))

            # Tabrakan Monyet & Item
            for item in g['items'][:]:
                item.update()
                if prect.colliderect(item.rect):
                    if item.type == 'banana':
                        g['score'] += 5
                        g['popups'].append(Popup("+5", item.x, item.y, (255, 230, 0)))
                        if s_catch:
                            s_catch.play()

                    elif item.type == 'rotten':
                        g['score'] = max(0, g['score'] - 10)
                        g['popups'].append(Popup("-10", item.x, item.y, (180, 100, 30)))
                        if s_bomb:
                            s_bomb.play()

                    elif item.type == 'bomb':
                        if g['invinc'] > 0:
                            g['popups'].append(Popup("KEBAL!", item.x, item.y, (0, 240, 255)))
                            if s_catch:
                                s_catch.play()
                        else:
                            g['lives'] -= 1
                            g['popups'].append(Popup("-1 NYAWA!", item.x, item.y, (255, 30, 30)))
                            if s_bomb:
                                s_bomb.play()
                            if g['lives'] <= 0:
                                g['over'] = True
                                stop_bgm()
                                if s_over:
                                    s_over.play()

                    elif item.type == 'bonus_heart':
                        if g['lives'] < MAX_LIVES:
                            g['lives'] += 1
                            g['popups'].append(Popup("+1 NYAWA!", item.x, item.y, (255, 105, 180)))
                        else:
                            g['popups'].append(Popup("NYAWA PENUH!", item.x, item.y, (255, 150, 180)))
                        if s_catch:
                            s_catch.play()

                    elif item.type == 'potion':
                        g['invinc'] = 20 * FPS
                        g['popups'].append(Popup("KEBAL BOM 20s!", item.x, item.y, (0, 255, 255)))
                        if s_catch:
                            s_catch.play()

                    elif item.type == 'plus':
                        g['score'] += 25
                        g['popups'].append(Popup("+25 SKOR BONUS!", item.x, item.y, (255, 215, 0)))
                        if s_catch:
                            s_catch.play()

                    g['items'].remove(item)

                elif item.y > HEIGHT + 20:
                    g['items'].remove(item)

            # Update Teks Popup Melayang
            for p in g['popups'][:]:
                p.update()
                if p.life <= 0:
                    g['popups'].remove(p)

            # Animasi Lari 5-Frame & Rotasi Menunduk
            off_y, bw, bh, tangle, sw, sh = 0, 0, 0, 0, 0, 0
            if not g['grounded']:
                spr = pygame.transform.flip(m_jump, True, False) if not g['facing_right'] else m_jump
                tangle = max(-25, min(25, (-g['yv'] * 2.0 if g['facing_right'] else g['yv'] * 2.0)))
            elif moving:
                g['step'] += (abs(g['xv']) / 8.8) * 0.28
                f_idx = int(g['step']) % len(r_frames)
                spr = r_frames[f_idx] if g['facing_right'] else l_frames[f_idx]
                off_y = -abs(math.sin(g['step'] * math.pi)) * 6.5
                sw = math.sin(g['step'] * math.pi * 2) * 4.0
                sh = -math.sin(g['step'] * math.pi * 2) * 3.0
                tangle = -(g['xv'] / 8.8) * 12.0
            else:
                spr = pygame.transform.flip(m_idle, True, False) if not g['facing_right'] else m_idle
                g['idle_t'] += 0.06
                bh = math.sin(g['idle_t']) * 2.5
                bw = -math.sin(g['idle_t']) * 1.5
                off_y = math.sin(g['idle_t'] * 0.5) * 1.8

            g['angle'] += (tangle - g['angle']) * 0.25
            scaled = pygame.transform.scale(spr, (int(80 + bw + sw), int(80 + bh + sh)))
            final_spr = pygame.transform.rotate(scaled, g['angle']) if abs(g['angle']) > 0.5 else scaled
            sp_rect = final_spr.get_rect(midbottom=(int(g['px'] + 40), int(g['py'] + 80 + off_y)))

    # Pergerakan Partikel Daun Hutan
    for lf in leaves:
        lf['sw'] += 0.05
        lf['x'] += lf['sx'] + math.sin(lf['sw']) * 0.4
        lf['y'] += lf['sy']
        if lf['x'] < -10:
            lf['x'] = WIDTH + 10
        if lf['y'] > HEIGHT + 10:
            lf['y'] = -10
            lf['x'] = random.randint(0, WIDTH)

    # --------------------------------------
    # C. RENDERING TAMPILAN KE CANVAS
    # --------------------------------------
    canvas.blit(bg_image, (0, 0))

    # Render Partikel Daun Melayang
    for lf in leaves:
        pygame.draw.rect(canvas, (60, 160, 50, 180), (int(lf['x']), int(lf['y']), lf['sz'], lf['sz']))

    # --- LAYAR START SCREEN MENU ---
    if g['state'] == 'START':
        px, py, pw, ph = WIDTH // 2 - 300, HEIGHT // 2 - 190, 600, 380
        glass = pygame.Surface((pw, ph), pygame.SRCALPHA)
        glass.fill((10, 25, 20, 195))
        pygame.draw.rect(glass, (255, 255, 255, 120), (0, 0, pw, ph), 3, border_radius=25)
        canvas.blit(glass, (px, py))

        # Akar-Akar Hijau Hiasan
        pygame.draw.arc(canvas, (34, 139, 34), (px - 15, py - 15, 90, 90), 0, 3.14, 6)
        pygame.draw.arc(canvas, (50, 205, 50), (px + pw - 75, py - 15, 90, 90), 0, 3.14, 6)
        pygame.draw.arc(canvas, (34, 139, 34), (px - 15, py + ph - 75, 90, 90), 3.14, 6.28, 6)
        pygame.draw.arc(canvas, (50, 205, 50), (px + pw - 75, py + ph - 75, 90, 90), 3.14, 6.28, 6)

        # Judul & Art Utama
        canvas.blit(f_title.render("HUNGRY MONKEY", True, (10, 30, 15)), (WIDTH // 2 - 180, HEIGHT // 2 - 165))
        canvas.blit(f_title.render("HUNGRY MONKEY", True, (255, 215, 0)), (WIDTH // 2 - 183, HEIGHT // 2 - 168))
        canvas.blit(title_art, (WIDTH // 2 - 90, int(HEIGHT // 2 - 105 + math.sin(g['t_anim']) * 6.0)))

        # Tombol PLAY 3D Mencolok
        is_hover = btn_play.collidepoint(mpos)
        btn_off = 3 if (is_hover and pygame.mouse.get_pressed()[0]) else 0
        pygame.draw.rect(canvas, (15, 75, 35), (btn_play.x, btn_play.y + 8, btn_play.width, btn_play.height), border_radius=18)

        m_rect = pygame.Rect(btn_play.x, btn_play.y + (2 if is_hover else 0) + btn_off, btn_play.width, btn_play.height)
        b_surf = pygame.Surface((m_rect.width, m_rect.height), pygame.SRCALPHA)
        b_surf.fill((46, 204, 113) if is_hover else (39, 174, 96))
        pygame.draw.rect(b_surf, (255, 255, 255, 80 if is_hover else 40), (0, 0, m_rect.width, 18), border_radius=18)
        pygame.draw.rect(b_surf, (255, 230, 100) if is_hover else (255, 255, 255, 200), (0, 0, m_rect.width, m_rect.height), 4 if is_hover else 3, border_radius=18)
        canvas.blit(b_surf, m_rect.topleft)

        btxt_str = "PLAY >>" if is_hover else "PLAY >"
        btxt_s = f_btn.render(btxt_str, True, (10, 40, 20))
        btxt_f = f_btn.render(btxt_str, True, (255, 255, 255))
        tx = m_rect.centerx - btxt_f.get_width() // 2
        ty = m_rect.centery - btxt_f.get_height() // 2
        canvas.blit(btxt_s, (tx + 2, ty + 2))
        canvas.blit(btxt_f, (tx, ty))

        canvas.blit(f_pop.render("Klik PLAY atau Tekan ENTER / SPASI untuk Mulai", True, (200, 240, 210)), (WIDTH // 2 - 195, HEIGHT // 2 + 155))

    # --- LAYAR GAMEPLAY UNTUK BERMAIN ---
    elif g['state'] == 'PLAYING':
        # Render Item Jatuh
        for item in g['items']:
            item.draw(canvas)

        # Render Monyet & Aura Kebal Potion
        if not g['over']:
            if g['invinc'] > 0:
                g['pulse'] += 0.15
                aura = pygame.Surface((110, 110), pygame.SRCALPHA)
                pygame.draw.circle(aura, (0, 220, 255, 75), (55, 55), int(45 + math.sin(g['pulse']) * 4.0))
                canvas.blit(aura, (sp_rect.centerx - 55, sp_rect.centery - 55))
            canvas.blit(final_spr, sp_rect.topleft)

        # Render Teks Popup Melayang
        for p in g['popups']:
            p.draw(canvas)

        # Top Bar HUD
        hud = pygame.Surface((WIDTH, 45), pygame.SRCALPHA)
        hud.fill((0, 0, 0, 140))
        canvas.blit(hud, (0, 0))

        canvas.blit(f_hud.render(f"Skor: {g['score']} / {WIN_SCORE}", True, (255, 255, 255)), (15, 11))

        diff = "Lvl 1: Santai" if g['score'] < 50 else ("Lvl 2: Waspada" if g['score'] < 120 else ("Lvl 3: Hujan Bom" if g['score'] < 210 else "Lvl MAX: Bencana"))
        color = (100, 255, 100) if g['score'] < 50 else ((255, 220, 0) if g['score'] < 120 else ((255, 120, 0) if g['score'] < 210 else (255, 40, 40)))
        canvas.blit(f_hud.render(f"[{diff}]", True, color), (180, 11))

        if g['invinc'] > 0:
            canvas.blit(f_hud.render(f"[ KEBAL: {int(math.ceil(g['invinc'] / FPS))}s ]", True, (0, 240, 255)), (450, 11))

        for i in range(g['lives']):
            canvas.blit(img_heart_ui, (WIDTH - 40 - (i * 35), 8))

        # Overlay Menang / Game Over (Monyet KO Tampil Jelas)
        if g['win'] or g['over']:
            ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            ov.fill((20, 50, 20, 210) if g['win'] else (0, 0, 0, 205))
            canvas.blit(ov, (0, 0))

            t_main = f_big.render("KAMU MENANG!" if g['win'] else "GAME OVER", True, (255, 220, 0) if g['win'] else (255, 50, 50))
            canvas.blit(t_main, (WIDTH // 2 - t_main.get_width() // 2, 45 if g['win'] else 30))

            if g['win']:
                t_sub = f_sub.render("Monyet Tidak Kelaparan Lagi!", True, (100, 255, 150))
                canvas.blit(t_sub, (WIDTH // 2 - t_sub.get_width() // 2, 110))
            else:
                canvas.blit(m_gameover, (WIDTH // 2 - m_gameover.get_width() // 2, 95))

            t_score = f_hud.render(f"Skor Akhir: {g['score']} Poin", True, (255, 255, 255))
            canvas.blit(t_score, (WIDTH // 2 - t_score.get_width() // 2, 230 if g['win'] else 245))

            t_rst = f_hud.render("Tekan SPASI / R / Klik Mouse untuk ke Menu Utama", True, (255, 230, 0))
            canvas.blit(t_rst, (WIDTH // 2 - t_rst.get_width() // 2, 300 if g['win'] else 300))

    # --------------------------------------
    # D. PROYEKSI SCALING CANVAS KE LAYAR TV
    # --------------------------------------
    screen.blit(pygame.transform.scale(canvas, (SCREEN_W, SCREEN_H)), (0, 0))
    pygame.display.flip()